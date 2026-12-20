# Exceptions

```python
from aioytm import (
    MusicSearchError,
    InvalidURLError,
    InvalidResponseError,
    NetworkError,
    HTTPError,
    RateLimitedError,
)
```

```text
Exception
└── MusicSearchError
    ├── InvalidURLError
    ├── InvalidResponseError
    ├── NetworkError
    └── HTTPError
        └── RateLimitedError
```

For how to handle them, see [Error handling](../guide/errors.md).

## `MusicSearchError`

Base class of every exception below. Also raised directly when a video looked
up by URL can't be played; the message is the reason YouTube gives.

## `InvalidURLError`

An argument that should be a video, playlist, artist or album ID or URL isn't
one. Raised before any request is made.

## `InvalidResponseError`

YouTube Music's response can't be parsed: it isn't a JSON object, it's an
unexpected redirect, or it lacks the parts the page needs (such as a title).

## `NetworkError`

The request failed at the connection level — DNS failure, refused or dropped
connection, or timeout — after all retries. The original `aiohttp` or
timeout error is available as `__cause__`.

## `HTTPError`

YouTube Music answered with an error status, or with an `error` object in
the response body.

| Attribute | Type | Description |
| --------- | ---- | ----------- |
| `status` | `int` | The HTTP status code (or the error object's code). |
| `message` | `str` | The reason given, if any. |

## `RateLimitedError`

A subclass of `HTTPError` for HTTP 429 (`status` is always `429`).

| Attribute | Type | Description |
| --------- | ---- | ----------- |
| `retry_after` | `float \| None` | Seconds the server asked to wait, or `None` if it didn't say. |
