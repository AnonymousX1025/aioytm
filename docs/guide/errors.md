# Error handling

Every error aioytm raises because of a request, a response or an invalid ID
is a [`MusicSearchError`](../reference/exceptions.md). You never need to
import `aiohttp` to handle failures.

```text
MusicSearchError
├── InvalidURLError        the ID or URL you passed isn't valid
├── InvalidResponseError   YouTube Music answered with something unexpected
├── NetworkError           connection failed or timed out (after retries)
└── HTTPError              YouTube Music answered with an error status
    └── RateLimitedError   HTTP 429: too many requests
```

## Catching errors

Catch the specific errors you can act on, and `MusicSearchError` for the
rest:

```python
from aioytm import (
    HTTPError,
    InvalidURLError,
    MusicSearchError,
    NetworkError,
    RateLimitedError,
)

try:
    songs = await yt.search(user_input)
except InvalidURLError:
    print("That link isn't a YouTube video.")
except RateLimitedError as error:
    print(f"Rate limited; retry in {error.retry_after or 60} seconds.")
except HTTPError as error:
    print(f"YouTube Music returned HTTP {error.status}: {error.message}")
except NetworkError:
    print("Couldn't reach YouTube Music.")
except MusicSearchError as error:
    print(f"Something else went wrong: {error}")
```

Order matters: `RateLimitedError` is an `HTTPError`, and every class here is
a `MusicSearchError`, so list the narrower ones first.

## What each error means

**`InvalidURLError`** — raised before any request, when an argument should be
a video, playlist, artist or album ID or URL and isn't: another website, a
malformed ID, an album ID that doesn't start with `MPRE`, a URL with a
username or password, and so on.

**`InvalidResponseError`** — the response wasn't what aioytm can parse: not
JSON, an unexpected redirect, or a page without the expected parts (for
example an album page with no title). This usually means the ID doesn't
exist, or YouTube changed its API — please
[open an issue](https://github.com/AnonymousX1025/aioytm/issues) if it keeps
happening for valid IDs.

**`NetworkError`** — the connection failed: DNS error, connection refused or
reset, or the request timed out. Raised only after all
[retries](configuration.md#retries-and-rate-limits) are used up.

**`HTTPError`** — YouTube Music answered with an error status, or with an
error object in a successful response. `status` is the HTTP code and
`message` the reason. `400` and `404` are not retried, as retrying wouldn't
help.

**`RateLimitedError`** — HTTP 429. `retry_after` is how many seconds the
server asked you to wait, or `None` if it didn't say. aioytm already retried
before raising this, or raised it immediately if the server asked for a wait
longer than `max_retry_after`.

**`MusicSearchError`** itself is also raised directly, for example when
`search()` is given a video URL that can't be played (`"ERROR: Video
unavailable"`).

## Errors that aren't `MusicSearchError`

These point to a bug in the calling code rather than a failed request, so
they use Python's built-in exceptions:

| Exception | When |
| --------- | ---- |
| `ValueError` | Empty query, `limit` not a positive integer, negative `retries`, `max_pages` below 1. |
| `TypeError` | A filter or mode given as a plain string instead of an enum member, e.g. `playlist_filter="featured"`. |
| `RuntimeError` | Making a request with a client that has already been closed. |

## Missing data is not an error

Absent data is returned as `None` or an empty list, not raised:

- `get_lyrics()` returns `None` for a track without lyrics.
- Optional fields such as `song.album` or `artist.description` are `None`
  when YouTube Music doesn't provide them.
- `get_artist()` keeps the page's shorter section lists if an expansion
  request fails, and `get_playlist()` returns the tracks fetched so far if a
  later page fails (with `complete=False`).

## Logging

aioytm logs retries and swallowed failures at `DEBUG` level under the
`aioytm` logger. It never configures logging itself. To see them:

```python
import logging

logging.basicConfig()
logging.getLogger("aioytm").setLevel(logging.DEBUG)
```
