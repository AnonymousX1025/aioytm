---
hide:
  - navigation
---

# aioytm

**An async Python client for YouTube Music.** Search songs, artists, albums
and playlists, fetch full artist/album/playlist pages, and get synced lyrics
with pronunciation and translation — no API key, no OAuth.

```python
import asyncio
from aioytm import YTMusic


async def main():
    async with YTMusic() as yt:
        song = (await yt.search("deja vu olivia rodrigo", limit=1))[0]
        print(song.title, "—", song.artists[0].name, song.url)

        lyrics = await yt.get_lyrics(song.video_id)
        if lyrics:
            print(lyrics.text)


asyncio.run(main())
```

[Get started :material-arrow-right:](getting-started/installation.md){ .md-button .md-button--primary }
[API reference](reference/client.md){ .md-button }

## Features

<div class="grid cards" markdown>

-   :material-magnify: **Search everything**

    ---

    Songs, artists, albums/singles/EPs and playlists, with pagination
    handled for you. Paste a YouTube URL and get that exact track.

    [:octicons-arrow-right-24: Searching](guide/search.md)

-   :material-text-box-outline: **Synced lyrics**

    ---

    Line-timed lyrics with a plain-text fallback, optional pronunciation
    and translation, and export to LRC or SRT.

    [:octicons-arrow-right-24: Lyrics](guide/lyrics.md)

-   :material-album: **Full pages**

    ---

    Artist bios and discographies, complete album track lists, and
    playlists of any size.

    [:octicons-arrow-right-24: Artists](guide/artists.md) ·
    [Albums](guide/albums.md) ·
    [Playlists](guide/playlists.md)

-   :material-shield-check-outline: **Built to be relied on**

    ---

    Typed dataclass results, one exception hierarchy, automatic retries
    that respect rate limits, and a cached visitor ID.

    [:octicons-arrow-right-24: Error handling](guide/errors.md)

</div>

## How it works

aioytm talks to **InnerTube**, the internal API that the music.youtube.com
web player and the YouTube Music Android app use. Requests go out as the web
client, except synced lyrics, which only the Android client receives. The
responses are parsed into plain Python dataclasses.

!!! warning "Unofficial"

    aioytm is not affiliated with, endorsed by or supported by Google or
    YouTube. InnerTube is undocumented and can change without notice, which
    can break this library until it is updated. Use it responsibly and
    respect YouTube's Terms of Service.
