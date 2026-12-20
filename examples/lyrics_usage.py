import asyncio
import json

from aioytm import YTMusic


async def fetch_synced_with_fallback():
    print("\n=== get_lyrics(video_id) — synced, falls back to plain if needed ===")

    async with YTMusic() as yt:
        lyrics = await yt.get_lyrics("ORrFJ63nlcA")

        if lyrics is None:
            print("No lyrics available for this track.")
            return

        print(f"Source:  {lyrics.source}")
        print(f"Synced:  {lyrics.synced}")
        print(f"Lines:   {len(lyrics.lines)}")

        if lyrics.synced:
            print("\n--- First few lines as .lrc ---")
            print("\n".join(lyrics.to_lrc().splitlines()[:5]))
        else:
            print("\n--- First few lines (plain) ---")
            print("\n".join(lyrics.text.splitlines()[:5]))


async def fetch_synced_only_no_fallback():
    print("\n=== get_lyrics(video_id, fallback=False) — synced only, or None ===")

    async with YTMusic() as yt:
        lyrics = await yt.get_lyrics("ORrFJ63nlcA", fallback=False)

        if lyrics is None:
            print("No synced lyrics available (and fallback is disabled).")
        else:
            print(f"Got {len(lyrics.lines)} synced lines.")


async def save_as_srt_and_json():
    print("\n=== saving lyrics as .srt and .json ===")

    async with YTMusic() as yt:
        lyrics = await yt.get_lyrics("ORrFJ63nlcA")

        if lyrics is None:
            print("No lyrics available.")
            return

        if lyrics.synced:
            with open("lyrics.srt", "w", encoding="utf-8") as file:
                file.write(lyrics.to_srt())
            print("Wrote lyrics.srt")

        with open("lyrics.json", "w", encoding="utf-8") as file:
            json.dump(lyrics.to_dict(), file, indent=4, ensure_ascii=False)
        print("Wrote lyrics.json")


async def by_url_instead_of_id():
    print("\n=== get_lyrics() also accepts a URL, same as search() ===")

    async with YTMusic() as yt:
        lyrics = await yt.get_lyrics("https://music.youtube.com/watch?v=ORrFJ63nlcA")
        print("Got lyrics" if lyrics else "No lyrics", "via URL lookup.")


async def main():
    await fetch_synced_with_fallback()
    await fetch_synced_only_no_fallback()
    await save_as_srt_and_json()
    await by_url_instead_of_id()


if __name__ == "__main__":
    asyncio.run(main())
