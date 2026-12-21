import asyncio
import json
import re
import time

import aiohttp

from ..constants import BASE_URL, CONSENT_COOKIE, DEFAULT_VISITOR_RETRY_DELAY
from ..exceptions import HTTPError, RateLimitedError

_YTCFG_PATTERN = re.compile(r"ytcfg\.set\s*\(\s*")

# Fast path: the visitor ID usually appears verbatim as a JSON string.
_VISITOR_DATA_PATTERN = re.compile(r'"VISITOR_DATA"\s*:\s*"([^"\\]+)"')


class Visitor:
    """Fetches and caches the anonymous visitor ID the web client sends.

    A failed lookup is remembered for `retry_delay` seconds, so a page
    that has no visitor ID (or a network hiccup) doesn't make every
    following request download the music.youtube.com home page again.
    """

    def __init__(
        self,
        ttl: float = 86400,
        timeout: float = 10,
        retry_delay: float = DEFAULT_VISITOR_RETRY_DELAY,
    ):
        self.ttl = ttl
        self.timeout = timeout
        self.retry_delay = retry_delay

        self._visitor_id: str | None = None
        self._expires_at = 0.0
        self._retry_at = 0.0
        self._lock = asyncio.Lock()

    @property
    def visitor_id(self) -> str | None:
        return self._visitor_id

    @property
    def valid(self) -> bool:
        return self._visitor_id is not None and time.monotonic() < self._expires_at

    @property
    def backing_off(self) -> bool:
        """True while a recent failed lookup is still being remembered."""

        return time.monotonic() < self._retry_at

    @classmethod
    def extract(cls, html: str) -> str | None:
        match = _VISITOR_DATA_PATTERN.search(html)

        if match:
            return match.group(1)

        decoder = json.JSONDecoder()

        for match in _YTCFG_PATTERN.finditer(html):
            try:
                # Decoding from an index avoids copying the rest of the page.
                config, _ = decoder.raw_decode(html, match.end())
            except json.JSONDecodeError:
                continue

            if not isinstance(config, dict):
                continue

            visitor_id = config.get("VISITOR_DATA") or (
                config.get("INNERTUBE_CONTEXT", {}).get("client", {}).get("visitorData")
            )

            if isinstance(visitor_id, str) and visitor_id:
                return visitor_id

        return None

    async def fetch(
        self,
        session: aiohttp.ClientSession,
        headers: dict | None = None,
        force: bool = False,
    ) -> str | None:
        """Return a cached visitor ID, or fetch+cache a new one if stale/missing.

        Returns `None` without a request while a recent failure is being
        remembered (unless `force`). Raises `HTTPError` on an error status
        and lets `aiohttp`/timeout errors propagate; any failure starts
        the back-off window.
        """

        if not force:
            if self.valid:
                return self._visitor_id

            if self.backing_off:
                return None

        async with self._lock:
            # Another task may have finished the lookup while we waited.
            if not force:
                if self.valid:
                    return self._visitor_id

                if self.backing_off:
                    return None

            try:
                visitor_id = await self._download(session, headers)
            except Exception:
                self._retry_at = time.monotonic() + self.retry_delay
                raise

            if visitor_id:
                self._visitor_id = visitor_id
                self._expires_at = time.monotonic() + self.ttl
                self._retry_at = 0.0
            else:
                self._retry_at = time.monotonic() + self.retry_delay

            return visitor_id

    @staticmethod
    def _with_consent(headers: dict | None) -> dict:
        """Add the consent cookie, keeping any cookies the caller already set."""

        headers = dict(headers or {})
        existing = next((key for key in headers if key.lower() == "cookie"), None)

        if existing is None:
            headers["Cookie"] = CONSENT_COOKIE
        elif "SOCS=" not in headers[existing]:
            headers[existing] = f"{headers[existing]}; {CONSENT_COOKIE}"

        return headers

    async def _download(self, session: aiohttp.ClientSession, headers: dict | None) -> str | None:
        async with session.get(
            BASE_URL,
            headers=self._with_consent(headers),
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            allow_redirects=False,
        ) as response:
            if response.status == 429:
                raise RateLimitedError("Visitor ID request was rate limited")

            if response.status != 200:
                raise HTTPError(response.status, "Visitor ID request failed")

            html = await response.text()

        return self.extract(html)

    def clear(self) -> None:
        self._visitor_id = None
        self._expires_at = 0.0
        self._retry_at = 0.0
