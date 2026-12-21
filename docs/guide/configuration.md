# Configuration

Everything is configured through [`YTMusic`](../reference/client.md#constructor)'s
constructor. The defaults suit most uses.

```python
yt = YTMusic(
    language="en",
    country="US",
    timeout=20,
    retries=2,
)
```

## Language and region

```python
async with YTMusic(language="ja", country="JP") as yt:
    ...
```

- `language` (`hl`) sets the language of text such as `"1.2M subscribers"`,
  section titles and some song titles.
- `country` (`gl`) sets the region used for availability and ranking.

!!! note

    `get_artist()` always fetches the artist page in English, whatever
    `language` is set to, because the page's sections are recognised by
    their English titles. Its text (such as the bio) is therefore in
    English.

## Timeouts

`timeout` is the total time allowed for one request, in seconds (default
`20`). It covers connecting, sending and reading the response. A request that
runs out of time is retried, then raised as
[`NetworkError`](errors.md).

## Retries and rate limits

Failed requests are retried up to `retries` times (default `2`, so at most 3
attempts):

| Failure | Retried? |
| ------- | -------- |
| Connection error or timeout | Yes |
| HTTP 500, 502, 503, 504 | Yes |
| HTTP 429 (rate limited) | Yes, waiting as long as `Retry-After` asks |
| Other HTTP errors (400, 403, 404, …) | No |

Between attempts aioytm waits 0.5 s, then 1 s, then 2 s and so on, each
randomly varied by ±50% so many clients don't retry at the same moment.

When a 429 response includes a `Retry-After` header, aioytm waits exactly
that long instead — unless it's longer than `max_retry_after` (default `30`
seconds), in which case it raises
[`RateLimitedError`](errors.md) straight away rather than blocking your code.

```python
# Never retry; fail fast.
yt = YTMusic(retries=0)

# Patient batch job: retry more, and wait out rate limits of up to 5 minutes.
yt = YTMusic(retries=5, max_retry_after=300)
```

## Proxies

A client that creates its own session follows the standard `HTTP_PROXY`,
`HTTPS_PROXY` and `NO_PROXY` environment variables. For any other proxy
setup, pass in your own [session](#sharing-an-aiohttp-session).

## Sharing an aiohttp session

By default each client creates its own `aiohttp.ClientSession`. To share one
(for connection pooling with the rest of your app, a proxy, or custom TLS
settings), pass it in:

```python
import aiohttp
from aioytm import YTMusic

async with aiohttp.ClientSession() as session:
    yt = YTMusic(session=session)
    songs = await yt.search("lofi")
    await yt.close()  # does not close your session
```

A client never closes a session you passed in — you own its lifecycle.

## Visitor ID

YouTube gives anonymous visitors an ID, and requests that send one are less
likely to be rate limited. aioytm fetches it once from the
music.youtube.com home page, caches it for `visitor_ttl` seconds (default 24
hours), and sends it with every web-client request.

- If the lookup fails, requests go ahead without an ID, and aioytm doesn't
  try again for 5 minutes.
- An HTTP 401, 403 or 429 during the lookup is raised, since the real
  request would fail too.
- `use_visitor=False` skips the lookup entirely, saving one request.
- The lookup sends a cookie-consent cookie (`SOCS=CAI`, "reject all"), so
  in the EU it gets the home page instead of a redirect to
  consent.youtube.com. Only that one request carries it; API requests
  don't, and nothing is stored in your session's cookie jar.

```python
await yt.get_visitor_id()  # fetch (or return the cached) ID
await yt.get_visitor_id(force=True)  # fetch a fresh one
print(yt.visitor_id)  # the cached ID, or None
```

## Pagination limit for searches

`max_pages` (default `10`) caps how many result pages one `search*()` call
reads while filling `limit`. It protects against endless result streams;
raise it if you ask for a large `limit`.

`get_playlist()` has its own `max_pages` argument, described in
[Playlists](playlists.md#big-playlists).

## Client versions

Requests identify themselves as a particular version of YouTube Music's web
player and Android app. When YouTube stops accepting an old version,
requests start failing until the library is updated. You can set newer
versions yourself without waiting for a release:

```python
yt = YTMusic(
    web_client_version="1.20270101.01.00",
    android_client_version="9.50.10",
)
```

Or with environment variables, which apply to every client:

| Variable | Overrides |
| -------- | --------- |
| `AIOYTM_WEB_CLIENT_VERSION` | Web client version |
| `AIOYTM_ANDROID_CLIENT_VERSION` | Android client version (synced lyrics) |
| `AIOYTM_WEB_API_KEY` | Web client API key |
| `AIOYTM_ANDROID_API_KEY` | Android client API key (none by default) |

An argument wins over an environment variable.

## Connection pool

A client creates at most 100 connections in total and 20 to
music.youtube.com at once, keeps idle connections open for 60 seconds, and
caches DNS lookups for 5 minutes. To change these, pass your own
[session](#sharing-an-aiohttp-session) with the connector you want.

## Running many requests at once

The client is safe to use from many tasks at the same time:

```python
import asyncio

queries = ["blinding lights", "levitating", "as it was"]

async with YTMusic() as yt:
    results = await asyncio.gather(*(yt.search(q, limit=1) for q in queries))
```

Keep the number of simultaneous requests modest (for example with an
`asyncio.Semaphore`) — sending hundreds at once is the quickest way to be
rate limited.

## Closing the client

Use `async with`, or call `await yt.close()` when you're done. A closed
client raises `RuntimeError` if used again. `yt.closed` tells you whether
it's been closed.
