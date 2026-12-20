"""Fetch synced lyrics with romanized text and an English translation.

Usage: python lyrics_with_translation.py "ZOSz3QMUAUc"
"""

import asyncio
import sys

from aioytm import LyricsFilter, LyricsMode, YTMusic


async def main(query: str) -> None:
    async with YTMusic() as yt:
        lyrics = await yt.get_lyrics(
            query, lyrics_filter=[LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION]
        )

    if lyrics is None:
        print("No lyrics found.")
        return

    print(f"Source: {lyrics.source}")

    if lyrics.translation_source:
        print(f"Translation: {lyrics.translation_source}")

    print(f"Pronunciation: {lyrics.has_pronunciation}, translation: {lyrics.has_translation}\n")

    for line in lyrics.lines[:12]:
        print(line.text)

        if line.pronunciation:
            print(f"  {line.pronunciation}")

        if line.translation:
            print(f"  {line.translation}")

    # Export each version, e.g. for a lyrics player:
    if lyrics.has_translation:
        with open("translation.lrc", "w", encoding="utf-8") as file:
            file.write(lyrics.to_lrc(mode=LyricsMode.TRANSLATION))

    if lyrics.has_pronunciation:
        with open("pronunciation.srt", "w", encoding="utf-8") as file:
            file.write(lyrics.to_srt(mode=LyricsMode.PRONUNCIATION))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "ZOSz3QMUAUc"))
