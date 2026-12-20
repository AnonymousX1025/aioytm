class MusicSearchError(Exception):
    """Base exception for every error raised by aioytm."""


class InvalidResponseError(MusicSearchError):
    """The API returned a response we don't know how to parse."""


class InvalidURLError(MusicSearchError):
    """A given value is not a supported YouTube URL or video ID."""


class NetworkError(MusicSearchError):
    """The request could not be completed (connection error or timeout)."""


class HTTPError(MusicSearchError):
    """The API answered with an HTTP error status (or an error object)."""

    def __init__(self, status: int, message: str = ""):
        self.status = status
        self.message = message
        super().__init__(f"HTTP {status}: {message}" if message else f"HTTP {status}")


class RateLimitedError(HTTPError):
    """HTTP 429: too many requests.

    `retry_after` is the number of seconds the server asked us to wait,
    or `None` if it didn't say.
    """

    def __init__(self, message: str = "", retry_after: float | None = None):
        self.retry_after = retry_after
        super().__init__(429, message)
