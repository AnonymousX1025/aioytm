import os

from ..constants import (
    ANDROID_API_KEY,
    BASE_URL,
    DEFAULT_COUNTRY,
    DEFAULT_LANGUAGE,
    WEB_API_KEY,
)


class ClientProfile:
    NAME: str
    CLIENT_ID: int

    # Default client version. YouTube periodically rejects old versions, so
    # it can be overridden per instance (`version=`) or with VERSION_ENV.
    VERSION: str
    VERSION_ENV: str | None = None

    USER_AGENT: str

    # Extra `context.client` fields specific to this client (platform, OS, ...).
    EXTRA_CONTEXT: dict = {}

    # Only the web client accepts (and benefits from) a visitor ID.
    SUPPORTS_VISITOR_ID: bool = False

    # Each client's own API key (None to send no key), and the environment
    # variable that can override it.
    API_KEY_ENV: str | None = None
    DEFAULT_API_KEY: str | None = None

    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        country: str = DEFAULT_COUNTRY,
        version: str | None = None,
    ):
        self.language = language
        self.country = country
        self.version = (
            version or (os.getenv(self.VERSION_ENV) if self.VERSION_ENV else None) or self.VERSION
        )

    @property
    def user_agent(self) -> str:
        return self.USER_AGENT

    @property
    def api_key(self) -> str | None:
        if self.API_KEY_ENV:
            override = os.getenv(self.API_KEY_ENV)
            if override:
                return override

        return self.DEFAULT_API_KEY

    def get_headers(self, visitor_id: str | None = None) -> dict:
        headers = {
            "Accept": "*/*",
            "Accept-Language": self.language,
            "Content-Type": "application/json",
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/",
            "User-Agent": self.user_agent,
            "X-YouTube-Client-Name": str(self.CLIENT_ID),
            "X-YouTube-Client-Version": self.version,
            "X-YouTube-Bootstrap-Logged-In": "false",
        }

        if visitor_id and self.SUPPORTS_VISITOR_ID:
            headers["X-Goog-Visitor-Id"] = visitor_id

        return headers

    def get_context(self, visitor_id: str | None = None) -> dict:
        client = {
            "hl": self.language,
            "gl": self.country,
            "clientName": self.NAME,
            "clientVersion": self.version,
            "userAgent": self.user_agent,
            **self.EXTRA_CONTEXT,
        }

        if visitor_id and self.SUPPORTS_VISITOR_ID:
            client["visitorData"] = visitor_id

        return {
            "client": client,
            "request": {
                "useSsl": True,
                "internalExperimentFlags": [],
                "consistencyTokenJars": [],
            },
        }


class WebRemix(ClientProfile):
    NAME = "WEB_REMIX"
    CLIENT_ID = 67
    VERSION = "1.20261213.16.00"
    VERSION_ENV = "AIOYTM_WEB_CLIENT_VERSION"

    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/159.0.0.0 Safari/537.36"
    )

    EXTRA_CONTEXT = {
        "platform": "DESKTOP",
        "osName": "Windows",
        "osVersion": "10.0",
        "browserName": "Chrome",
        "browserVersion": "159.0.0.0",
    }

    SUPPORTS_VISITOR_ID = True
    API_KEY_ENV = "AIOYTM_WEB_API_KEY"
    DEFAULT_API_KEY = WEB_API_KEY


class AndroidMusic(ClientProfile):
    """The YouTube Music Android app. Needed for synced/timed lyrics."""

    NAME = "ANDROID_MUSIC"
    CLIENT_ID = 21
    VERSION = "9.47.52"
    VERSION_ENV = "AIOYTM_ANDROID_CLIENT_VERSION"

    USER_AGENT = "com.google.android.apps.youtube.music/9.47.52 (Linux; U; Android 16) gzip"

    EXTRA_CONTEXT = {
        "platform": "MOBILE",
        "osName": "Android",
        "osVersion": "16",
        "androidSdkVersion": 36,
    }

    SUPPORTS_VISITOR_ID = False
    API_KEY_ENV = "AIOYTM_ANDROID_API_KEY"
    DEFAULT_API_KEY = ANDROID_API_KEY

    @property
    def user_agent(self) -> str:
        return f"com.google.android.apps.youtube.music/{self.version} (Linux; U; Android 16) gzip"
