# Quickstart

Every method of [`YTMusic`](../reference/client.md) is a coroutine, so call
it with `await` inside an `async` function.

## Create a client

Use the client as an async context manager. It opens one HTTP session,
reuses it for every request, and closes it when the block ends:

```python
import asyncio
from aioytm import YTMusic


async def main():
    async with YTMusic() as yt:
        ...  # make requests here


asyncio.run(main())
```

Create one client and reuse it for many requests; creating a new client per
request throws away its connection pool and cached visitor ID.

## Search for a song

```python
songs = await yt.search("blinding lights", limit=5)

for song in songs:
    artists = ", ".join(artist.name for artist in song.artists)
    print(f"{song.title} — {artists} [{song.duration}] {song.url}")
```

Each result is a [`Song`](../reference/models.md#song) dataclass, with
fields such as `title`, `video_id`, `artists`, `album`, `duration` and
`thumbnail`.

## Get its lyrics

```python
lyrics = await yt.get_lyrics(songs[0].video_id)

if lyrics is None:
    print("No lyrics for this track")
elif lyrics.synced:
    for line in lyrics.lines[:5]:
        print(f"{line.start_ms / 1000:6.2f}s  {line.text}")
else:
    print(lyrics.text)
```

## Open the album

```python
song = songs[0]

if song.album and song.album.id:  # not every track belongs to an album
    album = await yt.get_album(song.album.id)  # id looks like "MPREb_..."

    print(album.title, album.year, f"{album.track_count} tracks")
    for track in album.tracks:
        print(track.track_number, track.title, track.duration)
```

## Turn results into JSON

Every result has `to_dict()`:

```python
import json

print(json.dumps(songs[0].to_dict(), indent=2, ensure_ascii=False))
```

## Handle errors

All errors raised by aioytm share one base class:

```python
from aioytm import MusicSearchError

try:
    songs = await yt.search("blinding lights")
except MusicSearchError as error:
    print("Request failed:", error)
```

## Where next

- [Searching](../guide/search.md) — artists, albums, playlists and URLs.
- [Lyrics](../guide/lyrics.md) — synced lyrics, translations, LRC/SRT.
- [Configuration](../guide/configuration.md) — language, country,
  timeouts, retries and shared sessions.
- The runnable scripts in
  [`examples/`](https://github.com/AnonymousX1025/aioytm/tree/master/examples).
