"""Search for artists and albums.

Usage: python search_artists_and_albums.py "ariana grande"
"""

import asyncio
import sys

from aioytm import YTMusic


async def main(query: str) -> None:
    async with YTMusic() as yt:
        artists = await yt.search_artists(query, limit=5)
        albums = await yt.search_albums(query, limit=5)

    print("Artists")

    for artist in artists:
        audience = artist.monthly_audience or artist.subscribers or "-"
        print(f"  {artist.name} ({audience})  {artist.id}")

    print("\nAlbums")

    for album in albums:
        names = ", ".join(artist.name for artist in album.artists) or "-"
        print(f"  {album.title} [{album.type}, {album.year}] by {names}  {album.id}")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "ariana grande"))
