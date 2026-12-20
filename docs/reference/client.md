# `YTMusic`

```python
from aioytm import YTMusic
```

The client. All request methods are coroutines. Use it as an async context
manager, or call [`close()`](#close) yourself.

```python
async with YTMusic() as yt:
    songs = await yt.search("lofi")
```

## Constructor { #constructor }

```python
YTMusic(
    language: str = "en",
    country: str = "US",
    session: aiohttp.ClientSession | None = None,
    timeout: float = 20,
    retries: int = 2,
    use_visitor: bool = True,
    visitor_ttl: float = 86400,
    max_pages: int = 10,
    web_client_version: str | None = None,
    android_client_version: str | None = None,
    max_retry_after: float = 30,
)
```

| Parameter | Description |
| --------- | ----------- |
| `language` | Language of returned text (`hl`). |
| `country` | Region for availability and ranking (`gl`). |
| `session` | An existing `aiohttp.ClientSession` to use. The client never closes a session you pass in. |
| `timeout` | Total time per request, in seconds. |
| `retries` | Extra attempts after a connection error, timeout, 429 or 5xx. |
| `use_visitor` | Fetch and send an anonymous visitor ID with web-client requests. |
| `visitor_ttl` | How long the visitor ID is cached, in seconds. |
| `max_pages` | Most result pages one `search*()` call reads. |
| `web_client_version` | Override the web client version. |
| `android_client_version` | Override the Android client version. |
| `max_retry_after` | Longest `Retry-After` (seconds) that is waited out; longer ones raise `RateLimitedError`. |

Raises `ValueError` if `max_pages < 1` or `retries < 0`. See
[Configuration](../guide/configuration.md) for details.

### Attributes

| Attribute | Description |
| --------- | ----------- |
| `visitor_id` | The cached visitor ID, or `None`. |
| `closed` | `True` once the client has been closed. |
| `http` | The underlying HTTP client (see [Raw API access](../guide/raw-api.md#any-endpoint)). |

## Searching

### `search()` { #search }

```python
async def search(query: str, limit: int = 10) -> list[Song]
```

Search for songs. If `query` is a YouTube URL or video ID, returns that one
song instead. [Guide](../guide/search.md#songs)

Raises `ValueError` for an empty query or a `limit` below 1, and
`InvalidURLError` for a YouTube URL that isn't a single video.

### `search_artists()` { #search_artists }

```python
async def search_artists(query: str, limit: int = 10) -> list[ArtistResult]
```

Search for artists. [Guide](../guide/search.md#artists)

### `search_albums()` { #search_albums }

```python
async def search_albums(query: str, limit: int = 10) -> list[AlbumResult]
```

Search for albums, singles and EPs. [Guide](../guide/search.md#albums-singles-and-eps)

### `search_playlists()` { #search_playlists }

```python
async def search_playlists(
    query: str,
    playlist_filter: PlaylistFilter = PlaylistFilter.FEATURED,
    limit: int = 10,
) -> list[PlaylistResult]
```

Search for playlists. `playlist_filter` must be a
[`PlaylistFilter`](enums.md#playlistfilter) member, otherwise `TypeError`.
[Guide](../guide/search.md#playlists)

### `extract_video_id()` { #extract_video_id }

```python
@staticmethod
def extract_video_id(value: str) -> str | None
```

The video ID in a YouTube URL or bare ID, or `None` if `value` isn't a URL
or ID at all (plain search text). Raises `InvalidURLError` for a URL that
isn't a single YouTube video, including URLs on other sites. Makes no
request.

## Pages

### `get_artist()` { #get_artist }

```python
async def get_artist(artist: str, expand: bool = True) -> ArtistDetails
```

An artist's page. `artist` is an artist ID or channel URL. With `expand`,
the albums, singles and playlists sections are fetched in full (up to three
extra concurrent requests). [Guide](../guide/artists.md)

### `get_album()` { #get_album }

```python
async def get_album(album: str) -> AlbumDetails
```

An album, single or EP with all its tracks. `album` is an `MPRE…` ID or a
`/browse/MPRE…` URL. [Guide](../guide/albums.md)

### `get_playlist()` { #get_playlist }

```python
async def get_playlist(
    playlist: str,
    limit: int | None = None,
    fetch_all: bool = True,
    max_pages: int = 100,
    browse_params: str | None = None,
) -> PlaylistDetails
```

A playlist and its tracks. [Guide](../guide/playlists.md)

| Parameter | Description |
| --------- | ----------- |
| `playlist` | Playlist ID (with or without `VL`) or a URL with `list=`. |
| `limit` | Stop after this many tracks. `None` for all. |
| `fetch_all` | `False` to fetch only the first page. |
| `max_pages` | Most pages to fetch. |
| `browse_params` | Extra page parameters, e.g. `ArtistDetails.songs_browse_params`. |

Raises `ValueError` if `limit` isn't a positive integer (or `None`), or if
`max_pages < 1`.

## Lyrics

### `get_lyrics()` { #get_lyrics }

```python
async def get_lyrics(
    query: str,
    synced: bool = True,
    fallback: bool = True,
    lyrics_filter: LyricsFilter | list[LyricsFilter] | None = None,
) -> Lyrics | None
```

A track's lyrics, or `None` if it has none. [Guide](../guide/lyrics.md)

| Parameter | Description |
| --------- | ----------- |
| `query` | Video ID or YouTube URL. |
| `synced` | Try synced (timed) lyrics first. |
| `fallback` | If synced lyrics aren't available, return plain lyrics instead of `None`. |
| `lyrics_filter` | [`LyricsFilter`](enums.md#lyricsfilter) member(s) for pronunciation and/or translation. Plain strings raise `TypeError`. |

Raises `InvalidURLError` if `query` isn't a video ID or YouTube URL.

### `get_lyrics_id()` { #get_lyrics_id }

```python
async def get_lyrics_id(video_id: str) -> str | None
```

The track's lyrics ID, or `None` if it has no lyrics. One request.

## Visitor ID

### `get_visitor_id()` { #get_visitor_id }

```python
async def get_visitor_id(force: bool = False) -> str | None
```

The cached visitor ID, fetching it first if needed (or always, with
`force`). Returns `None` if it can't be fetched (or `use_visitor=False`),
and raises `HTTPError` for a 401, 403 or 429.
[Details](../guide/configuration.md#visitor-id)

## Raw requests

`search_raw()`, `get_continuation()`, `player_raw()`, `browse_raw()`,
`playlist_continuation_raw()`, `lyrics_next_raw()`, `lyrics_browse_raw()`
and `lyrics_continuation_raw()` return unparsed responses. See
[Raw API access](../guide/raw-api.md).

## Lifecycle

### `close()` { #close }

```python
async def close() -> None
```

Close the client and its session (unless you passed the session in). Called
automatically at the end of `async with`.
