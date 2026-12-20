from dataclasses import dataclass, field

from ..enums import LyricsMode


@dataclass(slots=True)
class LyricLine:
    text: str
    start_ms: int | None = None
    end_ms: int | None = None
    pronunciation: str | None = None
    translation: str | None = None


@dataclass(slots=True)
class Lyrics:
    synced: bool
    text: str
    lines: list[LyricLine] = field(default_factory=list)
    source: str | None = None
    video_id: str = ""
    lyrics_id: str = ""
    translation_source: str | None = None

    @property
    def has_pronunciation(self) -> bool:
        return any(line.pronunciation is not None for line in self.lines)

    @property
    def has_translation(self) -> bool:
        return any(line.translation is not None for line in self.lines)

    @staticmethod
    def _line_text(line: LyricLine, mode: LyricsMode) -> str:
        # Instrumental/blank lines carry no pronunciation or translation,
        # so they fall back to the original text to keep timings intact.
        if mode is LyricsMode.ORIGINAL:
            return line.text

        value = getattr(line, mode.value)
        return line.text if value is None else value

    def _check_mode(self, mode: LyricsMode) -> None:
        if not isinstance(mode, LyricsMode):
            raise TypeError(
                "mode must be a LyricsMode member (LyricsMode.ORIGINAL, "
                "LyricsMode.PRONUNCIATION or LyricsMode.TRANSLATION), not a plain string"
            )

        if mode is LyricsMode.PRONUNCIATION and not self.has_pronunciation:
            raise ValueError("These lyrics have no pronunciation")

        if mode is LyricsMode.TRANSLATION and not self.has_translation:
            raise ValueError("These lyrics have no translation")

    def to_lrc(self, mode: LyricsMode = LyricsMode.ORIGINAL) -> str:
        """Export as LRC. `mode` is a `LyricsMode` member."""

        if not self.synced:
            raise ValueError("to_lrc() requires synced lyrics")

        self._check_mode(mode)

        return "\n".join(
            f"{self._format_lrc_timestamp(line.start_ms)}{self._line_text(line, mode)}"
            for line in self.lines
        )

    def to_srt(self, mode: LyricsMode = LyricsMode.ORIGINAL) -> str:
        """Export as SRT. `mode` is a `LyricsMode` member."""

        if not self.synced:
            raise ValueError("to_srt() requires synced lyrics")

        self._check_mode(mode)

        subtitles = []

        for index, line in enumerate(self.lines, start=1):
            start = self._format_srt_timestamp(line.start_ms)
            end = self._format_srt_timestamp(line.end_ms)

            subtitles.append(f"{index}\n{start} --> {end}\n{self._line_text(line, mode)}")

        return "\n\n".join(subtitles)

    def to_dict(self) -> dict:
        data = {
            "video_id": self.video_id,
            "lyrics_id": self.lyrics_id,
            "synced": self.synced,
            "source": self.source,
            "text": self.text,
            "lines": [],
        }

        if self.translation_source:
            data["translation_source"] = self.translation_source

        for line in self.lines:
            item = {
                "text": line.text,
                "start_ms": line.start_ms,
                "end_ms": line.end_ms,
            }

            # Only present when the lyrics were fetched with these enabled.
            if line.pronunciation is not None:
                item["pronunciation"] = line.pronunciation

            if line.translation is not None:
                item["translation"] = line.translation

            data["lines"].append(item)

        return data

    @staticmethod
    def _format_lrc_timestamp(milliseconds: int) -> str:
        minutes, remaining = divmod(milliseconds, 60000)
        seconds, milliseconds = divmod(remaining, 1000)
        return f"[{minutes:02d}:{seconds:02d}.{milliseconds // 10:02d}]"

    @staticmethod
    def _format_srt_timestamp(milliseconds: int) -> str:
        hours, remaining = divmod(milliseconds, 3600000)
        minutes, remaining = divmod(remaining, 60000)
        seconds, milliseconds = divmod(remaining, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"
