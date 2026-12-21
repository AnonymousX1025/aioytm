"""The HTTP layer, against a real local aiohttp server."""

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

import aioytm.innertube.transport as transport_module
import aioytm.innertube.visitor as visitor_module
from aioytm import HTTPError, InvalidResponseError, NetworkError, RateLimitedError
from aioytm.innertube import AiohttpClient, Visitor

HOME_PAGE = '<script>ytcfg.set({"VISITOR_DATA": "CgtWSVNJVE9S", "OTHER": 1});</script>'


class FakeYouTube:
    """A tiny stand-in for music.youtube.com that records what it was sent."""

    def __init__(self):
        self.api_calls = []
        self.home_calls = 0
        self.responses = []  # queued (status, json_body, headers) for the API
        self.home_status = 200
        self.home_body = HOME_PAGE
        self.home_cookies = []
        self.eu = False  # redirect to the consent page without a SOCS cookie

    async def api(self, request):
        self.api_calls.append(
            {
                "headers": dict(request.headers),
                "body": await request.json(),
                "query": dict(request.query),
            }
        )
        status, body, headers = self.responses.pop(0) if self.responses else (200, {"ok": True}, {})
        return web.json_response(body, status=status, headers=headers)

    async def home(self, request):
        self.home_calls += 1
        self.home_cookies.append(request.headers.get("Cookie"))

        if self.eu and "SOCS" not in request.cookies:
            raise web.HTTPFound("https://consent.youtube.com/m?continue=https://music.youtube.com/")

        return web.Response(text=self.home_body, status=self.home_status, content_type="text/html")


@pytest.fixture
async def fake(monkeypatch):
    youtube = FakeYouTube()
    app = web.Application()
    app.router.add_post("/youtubei/v1/{endpoint}", youtube.api)
    app.router.add_get("/", youtube.home)

    server = TestServer(app)
    await server.start_server()

    base = str(server.make_url("")).rstrip("/")
    monkeypatch.setattr(transport_module, "API_URL", f"{base}/youtubei/v1")
    monkeypatch.setattr(visitor_module, "BASE_URL", base)
    # Keep retries instant.
    monkeypatch.setattr(AiohttpClient, "_backoff", lambda self, attempt: 0)

    yield youtube

    await server.close()


async def test_successful_request_sends_visitor_id_and_context(fake):
    async with AiohttpClient(retries=0) as http:
        data = await http.request("search", payload={"query": "x"})

    assert data == {"ok": True}
    call = fake.api_calls[0]
    assert call["headers"]["X-Goog-Visitor-Id"] == "CgtWSVNJVE9S"
    assert call["body"]["context"]["client"]["visitorData"] == "CgtWSVNJVE9S"
    assert call["query"]["prettyPrint"] == "false"


async def test_android_requests_skip_the_visitor_lookup(fake):
    async with AiohttpClient(retries=0) as http:
        await http.request("browse", payload={}, profile=http.android_client)

    assert fake.home_calls == 0
    assert "X-Goog-Visitor-Id" not in fake.api_calls[0]["headers"]


async def test_visitor_id_is_fetched_once_and_cached(fake):
    async with AiohttpClient(retries=0) as http:
        for _ in range(3):
            await http.request("search", payload={})

    assert fake.home_calls == 1


async def test_a_failed_visitor_lookup_is_remembered(fake):
    fake.home_body = "<html>no config here</html>"

    async with AiohttpClient(retries=0) as http:
        for _ in range(3):
            await http.request("search", payload={})

        assert http.visitor_id is None

    assert fake.home_calls == 1
    assert len(fake.api_calls) == 3


async def test_visitor_lookup_sends_the_consent_cookie(fake):
    async with AiohttpClient(retries=0) as http:
        await http.request("search", payload={})

    assert fake.home_cookies == ["SOCS=CAI"]
    # Only the lookup carries it: API calls are unchanged.
    assert "Cookie" not in fake.api_calls[0]["headers"]


async def test_visitor_id_is_found_behind_the_eu_consent_redirect(fake):
    fake.eu = True

    async with AiohttpClient(retries=0) as http:
        await http.request("search", payload={})

        assert http.visitor_id == "CgtWSVNJVE9S"

    assert fake.api_calls[0]["headers"]["X-Goog-Visitor-Id"] == "CgtWSVNJVE9S"


def test_consent_cookie_keeps_existing_cookies():
    assert Visitor._with_consent(None) == {"Cookie": "SOCS=CAI"}
    assert Visitor._with_consent({"cookie": "PREF=hl=en"}) == {"cookie": "PREF=hl=en; SOCS=CAI"}
    assert Visitor._with_consent({"Cookie": "SOCS=CAE"}) == {"Cookie": "SOCS=CAE"}


async def test_visitor_rate_limit_is_raised(fake):
    fake.home_status = 429

    async with AiohttpClient(retries=0) as http:
        with pytest.raises(RateLimitedError):
            await http.request("search", payload={})


async def test_http_errors_are_wrapped(fake):
    fake.responses = [(404, {}, {})]

    async with AiohttpClient(retries=3, use_visitor=False) as http:
        with pytest.raises(HTTPError) as info:
            await http.request("search", payload={})

    assert info.value.status == 404
    assert len(fake.api_calls) == 1  # 404 is not retried


async def test_server_errors_are_retried(fake):
    fake.responses = [(503, {}, {}), (502, {}, {}), (200, {"ok": 1}, {})]

    async with AiohttpClient(retries=2, use_visitor=False) as http:
        assert await http.request("search", payload={}) == {"ok": 1}

    assert len(fake.api_calls) == 3


async def test_429_is_retried_honouring_retry_after(fake):
    fake.responses = [(429, {}, {"Retry-After": "0"}), (200, {"ok": 1}, {})]

    async with AiohttpClient(retries=1, use_visitor=False) as http:
        assert await http.request("search", payload={}) == {"ok": 1}


async def test_429_with_a_long_retry_after_is_raised_immediately(fake):
    fake.responses = [(429, {}, {"Retry-After": "3600"})]

    async with AiohttpClient(retries=3, use_visitor=False) as http:
        with pytest.raises(RateLimitedError) as info:
            await http.request("search", payload={})

    assert info.value.retry_after == 3600
    assert len(fake.api_calls) == 1


async def test_api_error_objects_become_http_errors(fake):
    fake.responses = [(200, {"error": {"code": "not-a-number", "message": "bad"}}, {})]

    async with AiohttpClient(retries=0, use_visitor=False) as http:
        with pytest.raises(HTTPError) as info:
            await http.request("search", payload={})

    assert info.value.status == 400
    assert info.value.message == "bad"


async def test_non_object_json_is_an_invalid_response(fake):
    fake.responses = [(200, [1, 2], {})]

    async with AiohttpClient(retries=0, use_visitor=False) as http:
        with pytest.raises(InvalidResponseError):
            await http.request("search", payload={})


async def test_connection_errors_become_network_errors(monkeypatch):
    monkeypatch.setattr(transport_module, "API_URL", "http://127.0.0.1:9/youtubei/v1")
    monkeypatch.setattr(AiohttpClient, "_backoff", lambda self, attempt: 0)

    async with AiohttpClient(retries=1, use_visitor=False) as http:
        with pytest.raises(NetworkError):
            await http.request("search", payload={})


def test_client_versions_can_be_overridden(monkeypatch):
    http = AiohttpClient(web_client_version="1.2.3")
    assert http.client.get_headers()["X-YouTube-Client-Version"] == "1.2.3"
    assert http.client.get_context()["client"]["clientVersion"] == "1.2.3"

    monkeypatch.setenv("AIOYTM_ANDROID_CLIENT_VERSION", "10.0.1")
    android = AiohttpClient().android_client
    assert android.version == "10.0.1"
    assert "/10.0.1 " in android.get_headers()["User-Agent"]


def test_visitor_extract_handles_both_layouts():
    assert Visitor.extract(HOME_PAGE) == "CgtWSVNJVE9S"

    nested = 'ytcfg.set({"INNERTUBE_CONTEXT": {"client": {"visitorData": "abc%3D"}}});'
    assert Visitor.extract(nested) == "abc%3D"
    assert Visitor.extract("ytcfg.set(not json); nothing") is None


def test_retry_after_parsing():
    assert transport_module._parse_retry_after("12") == 12
    assert transport_module._parse_retry_after(None) is None
    assert transport_module._parse_retry_after("garbage") is None
    assert transport_module._parse_retry_after("Wed, 21 Oct 2015 07:28:00 GMT") == 0


def test_visitor_lookup_uses_the_client_timeout():
    assert AiohttpClient(timeout=45).visitor.timeout == 45


async def test_own_session_honours_proxy_environment_variables():
    async with AiohttpClient() as http:
        session = await http.get_session()
        assert session.trust_env is True
