import asyncio

from aioytm import InvalidURLError, MusicSearchError, YTMusic


async def search_by_query():
    print("\n=== search('perfect ed sheeran') ===")

    async with YTMusic() as yt:
        songs = await yt.search("perfect ed sheeran", limit=5)

        for song in songs:
            artist_names = ", ".join(a.name for a in song.artists)
            print(f"- {song.title} — {artist_names} [{song.duration}] {song.url}")


async def search_by_url():
    print("\n=== search(<a YouTube Music URL>) ===")

    async with YTMusic() as yt:
        # Any of these resolve to the same single song instead of running
        # a text search: a bare video ID, a youtu.be link, or a full
        # music.youtube.com/watch?v=... URL (with or without extra params).
        songs = await yt.search("https://music.youtube.com/watch?v=lYBUbBu4W08")
        song = songs[0]

        print(f"Title:    {song.title}")
        print(f"Artists:  {[a.name for a in song.artists]}")
        print(f"Duration: {song.duration} ({song.duration_seconds}s)")
        print(f"Views:    {song.views}")
        print(f"Explicit: {song.explicit}")
        print(f"Thumb:    {song.thumbnail}")


async def as_plain_dicts():
    print("\n=== Song.to_dict() for JSON-friendly output ===")

    async with YTMusic() as yt:
        songs = await yt.search("lofi hip hop radio", limit=2)
        for song in songs:
            print(song.to_dict())


async def handle_errors():
    print("\n=== error handling ===")

    async with YTMusic() as yt:
        try:
            await yt.search("https://vimeo.com/12345")
        except InvalidURLError as error:
            print(f"InvalidURLError (expected): {error}")

        try:
            await yt.search("")
        except ValueError as error:
            print(f"ValueError (expected): {error}")

        try:
            # A syntactically valid but nonexistent video ID.
            await yt.search("00000000000")
        except MusicSearchError as error:
            print(f"MusicSearchError (expected): {error}")


async def reusing_a_session():
    """Share one aiohttp.ClientSession across several YTMusic instances."""

    print("\n=== sharing a session across calls ===")

    import aiohttp

    async with aiohttp.ClientSession() as session:
        yt = YTMusic(session=session)

        songs = await yt.search("arcade fire", limit=3)
        print(f"Got {len(songs)} songs using a caller-supplied session.")

        # Since we didn't create the session, close() leaves it open;
        # only the caller who made it should close it.
        await yt.close()


async def main():
    await search_by_query()
    await search_by_url()
    await as_plain_dicts()
    await handle_errors()
    await reusing_a_session()


if __name__ == "__main__":
    asyncio.run(main())
