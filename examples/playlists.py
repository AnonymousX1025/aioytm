"""Search playlists, then fetch one with all of its tracks.

Usage: python playlists.py "blackpink" [featured|community|all]
"""

import asyncio
import sys

from aioytm import PlaylistFilter, YTMusic


async def main(query: str, category: PlaylistFilter) -> None:
    async with YTMusic() as yt:
        results = await yt.search_playlists(query, playlist_filter=category, limit=5)

        for playlist in results:
            print(
                f"{playlist.title}  [{playlist.category}] by {playlist.owner or '-'}  {playlist.id}"
            )

        if not results:
            print("No playlists found.")
            return

        # Every page is fetched by default. Use limit=... to stop early.
        playlist = await yt.get_playlist(results[0].id)

        print(
            f"\n{playlist.title}: {len(playlist.tracks)} tracks ({playlist.track_count} reported)"
        )
        print(f"complete={playlist.complete}, unplayable={playlist.unavailable_count}")

        for track in playlist.tracks[:10]:
            artists = ", ".join(artist.name for artist in track.artists)
            print(f"  {track.position:>3}. {track.title} - {artists}  {track.duration}")


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "blackpink"
    category = PlaylistFilter(sys.argv[2]) if len(sys.argv) > 2 else PlaylistFilter.FEATURED

    asyncio.run(main(query, category))
