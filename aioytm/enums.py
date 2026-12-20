from enum import StrEnum


class PlaylistFilter(StrEnum):
    FEATURED = "featured"
    COMMUNITY = "community"
    ALL = "all"


class LyricsFilter(StrEnum):
    PRONUNCIATION = "pronunciation"
    TRANSLATION = "translation"


class LyricsMode(StrEnum):
    """Which text `Lyrics.to_lrc()` / `Lyrics.to_srt()` export."""

    ORIGINAL = "original"
    PRONUNCIATION = "pronunciation"
    TRANSLATION = "translation"
