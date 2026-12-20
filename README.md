# aioytm

[![CI](https://github.com/AnonymousX1025/aioytm/actions/workflows/ci.yml/badge.svg)](https://github.com/AnonymousX1025/aioytm/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/aioytm.svg)](https://pypi.org/project/aioytm/)
[![Python](https://img.shields.io/pypi/pyversions/aioytm.svg)](https://pypi.org/project/aioytm/)
[![Docs](https://img.shields.io/badge/docs-github%20pages-blue)](https://anonymousx1025.github.io/aioytm/)

An async Python client for YouTube Music: search, synced lyrics (with
pronunciation and translation), and full artist, album and playlist pages.
No API key, no OAuth.

**[Documentation](https://anonymousx1025.github.io/aioytm/)** ·
[Quickstart](https://anonymousx1025.github.io/aioytm/getting-started/quickstart/) ·
[API reference](https://anonymousx1025.github.io/aioytm/reference/client/) ·
[Changelog](CHANGELOG.md)

> **Disclaimer:** aioytm is unofficial. It uses YouTube Music's internal,
> undocumented API, is not affiliated with or endorsed by Google or YouTube,
> and may break whenever that API changes.

## Install

```bash
pip install aioytm
```

Requires Python 3.11+. Add the `speed` extra (`pip install "aioytm[speed]"`)
for faster JSON parsing with `orjson`.

## Example

```python
import asyncio
from aioytm import LyricsFilter, YTMusic


async def main():
    async with YTMusic() as yt:
        songs = await yt.search("deja vu olivia rodrigo", limit=5)
        song = songs[0]
        print(song.title, "—", ", ".join(a.name for a in song.artists), song.url)

        lyrics = await yt.get_lyrics(song.video_id, lyrics_filter=LyricsFilter.TRANSLATION)
        if lyrics and lyrics.synced:
            print(lyrics.to_lrc())

        if song.album and song.album.id:
            album = await yt.get_album(song.album.id)
            print(album.title, [track.title for track in album.tracks])


asyncio.run(main())
```

## Features

- **Search** songs, artists, albums/singles/EPs and playlists, with
  pagination handled for you. Pass a YouTube URL to get that exact track.
- **Lyrics**: synced lyrics with a plain-text fallback, optional
  pronunciation and translation, and LRC/SRT export.
- **Pages**: artist bios and full discographies, complete album track lists,
  and playlists of any size.
- **Typed results**: slotted dataclasses with `to_dict()` for JSON.
- **Reliable**: one exception hierarchy (no `aiohttp` errors leak out),
  automatic retries that respect rate limits, and a cached visitor ID.

See the [examples](examples/) folder for runnable scripts.

## Contributing

Bug reports and pull requests are welcome. See
[Contributing](https://anonymousx1025.github.io/aioytm/project/contributing/)
for the development setup.

## License

[MIT](LICENSE)
