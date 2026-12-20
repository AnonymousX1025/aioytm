"""Search for an artist, then print their page and their latest album.

Usage: python artist_and_album_details.py "harnoor"
"""

import asyncio
import sys

from aioytm import YTMusic


async def main(query: str) -> None:
    async with YTMusic() as yt:
        artists = await yt.search_artists(query, limit=1)

        if not artists:
            print("No artist found.")
            return

        # expand=False makes this a single request; the default also fetches
        # the complete albums, singles & EPs and playlists sections.
        artist = await yt.get_artist(artists[0].id)

        print(
            f"{artist.name}  ({artist.subscribers or '-'} subscribers, {artist.monthly_audience or '-'} monthly)"
        )
        print(
            f"{len(artist.albums)} albums, {len(artist.singles)} singles & EPs, {len(artist.playlists)} playlists"
        )

        print("\nTop songs")

        for song in artist.top_songs:
            print(f"  {song.title}  {song.views or ''}")

        releases = artist.albums or artist.singles

        if not releases:
            return

        album = await yt.get_album(releases[0].id)

        print(
            f"\n{album.title} [{album.type}, {album.year}]  {album.track_count} tracks, {album.duration}"
        )

        for track in album.tracks:
            print(f"  {track.track_number:>2}. {track.title}  {track.duration}")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "harnoor"))
