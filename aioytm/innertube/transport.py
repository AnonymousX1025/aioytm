import asyncio
import email.utils
import logging
import random
import time

import aiohttp

from ..constants import (
    API_URL,
    DEFAULT_COUNTRY,
    DEFAULT_LANGUAGE,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
    DEFAULT_VISITOR_TTL,
    MAX_RETRY_AFTER,
)
from ..exceptions import HTTPError, InvalidResponseError, NetworkError, RateLimitedError
from .context import AndroidMusic, ClientProfile, WebRemix
from .visitor import Visitor

try:  # Optional speed-up: `pip install aioytm[speed]`
    import orjson

    _json_loads = orjson.loads
except ImportError:  # pragma: no cover - depends on the environment
    import json

    _json_loads = json.loads

logger = logging.getLogger(__name__)

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
NETWORK_EXCEPTIONS = (aiohttp.ClientError, asyncio.TimeoutError)

# Visitor-ID retrieval failures that should propagate instead of being
# swallowed, since they indicate the caller is being actively blocked
# rather than hitting a transient network hiccup.
_VISITOR_FATAL_STATUS = frozenset({401, 403, 429})


def _parse_retry_after(value: str | None) -> float | None:
    """Seconds to wait from a `Retry-After` header (delay or HTTP date)."""

    if not value:
        return None

    value = value.strip()

    try:
        return max(0.0, float(value))
    except ValueError:
        pass

    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None

    return max(0.0, when.timestamp() - time.time())


class AiohttpClient:
    """Sends InnerTube requests, with retry/backoff and a shared session.

    Requests default to the web client (`self.client`); pass `profile=`
    to `request()` to send as a different client (e.g. `self.android_client`,
    which some endpoints like synced lyrics require).

    Every failure is raised as a `MusicSearchError` subclass:
    `HTTPError` / `RateLimitedError` for error statuses, `NetworkError`
    for connection problems and timeouts, `InvalidResponseError` for
    responses that aren't the expected JSON.
    """

    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        country: str = DEFAULT_COUNTRY,
        session: aiohttp.ClientSession | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        use_visitor: bool = True,
        visitor_ttl: float = DEFAULT_VISITOR_TTL,
        connection_limit: int = 100,
        connection_limit_per_host: int = 20,
        web_client_version: str | None = None,
        android_client_version: str | None = None,
        max_retry_after: float = MAX_RETRY_AFTER,
    ):
        if retries < 0:
            raise ValueError("retries cannot be negative")

        self.retries = retries
        self.use_visitor = use_visitor
        self.max_retry_after = max_retry_after

        self.connection_limit = connection_limit
        self.connection_limit_per_host = connection_limit_per_host

        self.timeout = aiohttp.ClientTimeout(total=timeout)

        self.client = WebRemix(language=language, country=country, version=web_client_version)
        self.android_client = AndroidMusic(
            language=language, country=country, version=android_client_version
        )

        self.visitor = Visitor(ttl=visitor_ttl, timeout=timeout)

        self._session = session
        self._owns_session = session is None
        self._closed = False
        self._lock = asyncio.Lock()

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def visitor_id(self) -> str | None:
        return self.visitor.visitor_id

    def _ready_session(self) -> aiohttp.ClientSession | None:
        if self._closed:
            raise RuntimeError("HTTP client is closed")

        if self._session is not None and self._session.closed:
            raise RuntimeError("HTTP session is closed")

        return self._session

    async def get_session(self) -> aiohttp.ClientSession:
        # Fast path: once the session exists no lock is needed.
        session = self._ready_session()

        if session is not None:
            return session

        async with self._lock:
            session = self._ready_session()

            if session is None:
                session = self._session = aiohttp.ClientSession(
                    timeout=self.timeout,
                    trust_env=True,
                    connector=aiohttp.TCPConnector(
                        limit=self.connection_limit,
                        limit_per_host=self.connection_limit_per_host,
                        ttl_dns_cache=300,
                        keepalive_timeout=60,
                    ),
                )

            return session

    async def get_visitor_id(self, force: bool = False) -> str | None:
        """Fetch (or return the cached) visitor ID, swallowing transient failures.

        Returns `None` on any non-fatal failure so a request can still
        proceed without one; re-raises (as `HTTPError`) on auth or
        rate-limit errors, since those usually mean the request itself
        would fail too.
        """

        if not self.use_visitor:
            return None

        if not force and (self.visitor.valid or self.visitor.backing_off):
            return self.visitor.visitor_id if self.visitor.valid else None

        session = await self.get_session()

        headers = {
            "Accept": "text/html",
            "Accept-Language": self.client.language,
            "User-Agent": self.client.user_agent,
        }

        try:
            return await self.visitor.fetch(session=session, headers=headers, force=force)

        except HTTPError as error:
            if error.status in _VISITOR_FATAL_STATUS:
                raise

            logger.debug("Visitor retrieval failed: HTTP %s", error.status)

        except NETWORK_EXCEPTIONS:
            logger.debug("Visitor retrieval failed", exc_info=True)

        return None

    def _backoff(self, attempt: int) -> float:
        # Exponential backoff with jitter, so parallel clients don't retry in lockstep.
        return 0.5 * (2**attempt) * random.uniform(0.5, 1.5)

    async def request(
        self,
        endpoint: str,
        payload: dict | None = None,
        params: dict | None = None,
        profile: ClientProfile | None = None,
        context_extra: dict | None = None,
    ) -> dict:
        """POST a JSON body to an InnerTube endpoint and return the parsed response.

        Sends as `profile` (default: the web client). `context_extra` is
        merged into the request context (e.g. `clickTracking`, `user`).
        Retries up to `self.retries` times on 429/5xx statuses and
        connection-level errors, with jittered exponential backoff (or
        the server's `Retry-After`, if it is at most `max_retry_after`).
        """

        profile = profile or self.client

        session = await self.get_session()

        # Only clients that send a visitor ID need one; skipping the lookup
        # for the others avoids an extra page download.
        visitor_id = await self.get_visitor_id() if profile.SUPPORTS_VISITOR_ID else None

        headers = profile.get_headers(visitor_id=visitor_id)
        context = profile.get_context(visitor_id=visitor_id)

        for key, value in (context_extra or {}).items():
            if isinstance(value, dict) and isinstance(context.get(key), dict):
                context[key] = {**context[key], **value}
            else:
                context[key] = value

        body = {**(payload or {}), "context": context}

        query_params = {"prettyPrint": "false", **(params or {})}

        if profile.api_key:
            query_params["key"] = profile.api_key

        url = f"{API_URL}/{endpoint}"

        for attempt in range(self.retries + 1):
            last_attempt = attempt >= self.retries

            try:
                return await self._send(session, url, query_params, headers, body)

            except RateLimitedError as error:
                wait = error.retry_after

                if last_attempt or (wait is not None and wait > self.max_retry_after):
                    raise

                delay = wait if wait is not None else self._backoff(attempt)

            except HTTPError as error:
                if error.status not in RETRYABLE_STATUS or last_attempt:
                    raise

                delay = self._backoff(attempt)

            except NETWORK_EXCEPTIONS as error:
                if last_attempt:
                    raise NetworkError(f"Request to {endpoint} failed: {error!r}") from error

                delay = self._backoff(attempt)

            logger.debug("Retrying %s in %.2fs (attempt %d)", endpoint, delay, attempt + 1)
            await asyncio.sleep(delay)

        # Unreachable: the loop above always returns or raises on its
        # final iteration. Kept as a defensive guard against future edits.
        raise InvalidResponseError("Exhausted retries without a response")

    async def _send(self, session, url, query_params, headers, body) -> dict:
        async with session.post(
            url,
            params=query_params,
            headers=headers,
            json=body,
            timeout=self.timeout,
            allow_redirects=False,
        ) as response:
            if 300 <= response.status < 400:
                raise InvalidResponseError("Unexpected API redirect")

            if response.status == 429:
                raise RateLimitedError(
                    response.reason or "Too Many Requests",
                    retry_after=_parse_retry_after(response.headers.get("Retry-After")),
                )

            if response.status >= 400:
                raise HTTPError(response.status, response.reason or "")

            try:
                data = await response.json(loads=_json_loads)
            except (ValueError, aiohttp.ContentTypeError) as error:
                raise InvalidResponseError("Invalid JSON response") from error

            if not isinstance(data, dict):
                raise InvalidResponseError("Expected a JSON object")

            if "error" in data:
                self._raise_api_error(data["error"])

            return data

    @staticmethod
    def _raise_api_error(error) -> None:
        if not isinstance(error, dict):
            raise InvalidResponseError("Invalid API error object")

        try:
            status = int(error.get("code", 400))
        except (TypeError, ValueError):
            status = 400

        message = str(error.get("message") or error.get("status") or "API error")

        if status == 429:
            raise RateLimitedError(message)

        raise HTTPError(status, message)

    async def close(self) -> None:
        async with self._lock:
            self._closed = True

            if self._owns_session and self._session is not None and not self._session.closed:
                await self._session.close()

            self.visitor.clear()

    async def __aenter__(self) -> "AiohttpClient":
        await self.get_session()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()
