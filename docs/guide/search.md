# Searching

aioytm has one search method per kind of result. Each takes a `query` and a
`limit` (default `10`), follows result pages until `limit` is reached, and
drops duplicates.

| Method | Returns |
| ------ | ------- |
| [`search()`](../reference/client.md#search) | `list[Song]` |
| [`search_artists()`](../reference/client.md#search_artists) | `list[ArtistResult]` |
| [`search_albums()`](../reference/client.md#search_albums) | `list[AlbumResult]` |
| [`search_playlists()`](../reference/client.md#search_playlists) | `list[PlaylistResult]` |

## Songs

```python
songs = await yt.search("deja vu olivia rodrigo", limit=5)

for song in songs:
    print(song.title, [a.name for a in song.artists], song.album and song.album.name)
```

`search()` returns music tracks only (the "Songs" filter on YouTube Music),
not music videos or podcasts.

Each result is a [`Song`](../reference/models.md#song). Its most useful
attributes:

| Attribute | Example |
| --------- | ------- |
| `song.id` | `"4NRXx6U8ABQ"` (the video ID) |
| `song.title` | `"Blinding Lights"` |
| `song.artists` | `[Artist(name="The Weeknd", id="UC…", url="…")]` |
| `song.album` | `Album(name="After Hours", id="MPREb_…", url="…")` or `None` |
| `song.duration` / `song.duration_seconds` | `"3:21"` / `201` |
| `song.views` | `"4.1B views"` |
| `song.explicit` | `False` |
| `song.url` | `"https://music.youtube.com/watch?v=4NRXx6U8ABQ"` |
| `song.thumbnail` | Best artwork URL |

See [Models → `Song`](../reference/models.md#song) for every field.

### Looking up a URL or video ID

If the query is a YouTube or YouTube Music URL, or an 11-character video ID,
`search()` fetches **that exact video** instead of running a text search and
returns a one-item list:

```python
songs = await yt.search("https://music.youtube.com/watch?v=dQw4w9WgXcQ")
songs = await yt.search("https://youtu.be/dQw4w9WgXcQ")
songs = await yt.search("dQw4w9WgXcQ")
```

Accepted URL forms:

- `music.youtube.com/watch?v=…`, `www.youtube.com/watch?v=…`, `m.youtube.com/watch?v=…`
- `youtu.be/…`
- `youtube.com/shorts/…`, `/live/…`, `/embed/…`, `/v/…`
- any of the above without `https://`

A URL on another site, or a YouTube URL that isn't a single video (such as a
channel or playlist URL), raises
[`InvalidURLError`](../reference/exceptions.md).

!!! note "Fewer fields for URL lookups"

    A URL lookup reads the video's player data, which has no album, radio or
    credits information. `album`, `radio_id`, `credits_id` and `share_id`
    are therefore `None`, and `artists` holds just the uploading channel.

To check a value yourself without making a request:

```python
YTMusic.extract_video_id("https://youtu.be/dQw4w9WgXcQ")  # "dQw4w9WgXcQ"
YTMusic.extract_video_id("lofi beats")  # None
```

## Artists

```python
artists = await yt.search_artists("taylor swift", limit=3)

for artist in artists:
    print(artist.name, artist.id, artist.subscribers, artist.monthly_audience)
```

Pass an artist's `id` to [`get_artist()`](artists.md) for the full page.

## Albums, singles and EPs

All three come back from the same search. Use `type` to tell them apart:

```python
albums = await yt.search_albums("midnights", limit=10)

for album in albums:
    print(f"{album.type:<6} {album.year}  {album.title}")  # type: "Album", "Single" or "EP"

full_albums = [a for a in albums if a.type == "Album"]
```

Pass an album's `id` (it starts with `MPRE`) to [`get_album()`](albums.md)
for the track list.

## Playlists

```python
from aioytm import PlaylistFilter

featured = await yt.search_playlists("chill")  # PlaylistFilter.FEATURED by default
community = await yt.search_playlists("chill", playlist_filter=PlaylistFilter.COMMUNITY)
both = await yt.search_playlists("chill", playlist_filter=PlaylistFilter.ALL, limit=20)
```

| Filter | What you get |
| ------ | ------------ |
| `PlaylistFilter.FEATURED` | Playlists made by YouTube Music itself (default). |
| `PlaylistFilter.COMMUNITY` | Playlists made by users. |
| `PlaylistFilter.ALL` | Featured first, then community, without duplicates. Both searches run at the same time. |

Each result's `category` says which group it came from. The filter must be a
`PlaylistFilter` member: a plain string such as `"featured"` raises
`TypeError`.

Pass a playlist's `id` to [`get_playlist()`](playlists.md) for its tracks.

## How many results you get

Results are fetched page by page until `limit` is reached, the results run
out, or `max_pages` pages (default `10`, set on the
[client](configuration.md)) have been read. You can therefore receive fewer
than `limit` results, never more.

## Invalid arguments

An empty query or a `limit` that isn't a positive integer raises
`ValueError` before any request is made.
