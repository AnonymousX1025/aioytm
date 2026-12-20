from ..models import LyricLine, Lyrics
from .base import BaseParser


class LyricsParser(BaseParser):
    """Finds a track's lyrics browse ID and parses timed/plain lyrics payloads."""

    def extract_lyrics_id(self, response: dict) -> str | None:
        """Find the lyrics `browseId` in a `/next` response, if the track has lyrics."""

        for endpoint in self.find_renderers(response, "browseEndpoint"):
            if not isinstance(endpoint, dict):
                continue

            browse_id = endpoint.get("browseId")
            if not isinstance(browse_id, str):
                continue

            is_lyrics_page = self.get_page_type(endpoint) == "MUSIC_PAGE_TYPE_TRACK_LYRICS"
            if is_lyrics_page or browse_id.startswith("MPLYt"):
                return browse_id

        return None

    def parse_timed_lyrics(self, response: dict) -> Lyrics | None:
        """Parse a synced/timed lyrics payload (only returned by the Android client)."""

        try:
            data = response["contents"]["elementRenderer"]["newElement"]["type"]["componentType"][
                "model"
            ]["timedLyricsModel"]["lyricsData"]
        except (KeyError, TypeError):
            return None

        lines = []

        for item in data.get("timedLyricsData", []):
            cue = item.get("cueRange", {})
            try:
                start_ms = int(cue["startTimeMilliseconds"])
                end_ms = int(cue["endTimeMilliseconds"])
            except (KeyError, ValueError, TypeError):
                continue

            if start_ms < 0 or end_ms < start_ms:
                continue

            lines.append(
                LyricLine(text=item.get("lyricLine", ""), start_ms=start_ms, end_ms=end_ms)
            )

        if not lines:
            return None

        source = data.get("sourceMessage", "").removeprefix("Source: ").strip() or None
        return Lyrics(
            synced=True,
            source=source,
            text="\n".join(line.text for line in lines),
            lines=lines,
        )

    def parse_plain_lyrics(self, response: dict) -> Lyrics | None:
        """Parse an unsynced lyrics payload (plain text, no per-line timing)."""

        for renderer in self.find_renderers(response, "musicDescriptionShelfRenderer"):
            if not isinstance(renderer, dict):
                continue

            description = renderer.get("description", {})
            footer = renderer.get("footer", {})

            text = "".join(run.get("text", "") for run in description.get("runs", []))
            text = text.replace("\r\n", "\n").replace("\r", "\n")

            if not text.strip():
                continue

            source = "".join(run.get("text", "") for run in footer.get("runs", []))
            source = source.removeprefix("Source: ").strip() or None

            lines = [LyricLine(text=line) for line in text.splitlines()]

            return Lyrics(synced=False, source=source, text=text, lines=lines)

        return None

    @staticmethod
    def is_instrumental(text: str) -> bool:
        """True for blank lines or lines made only of music symbols (e.g. "♪")."""

        text = text.strip()
        return not text or all(char in "♪♫♬♩♭♮♯ " for char in text)

    def extract_extended_tokens(self, response: dict) -> dict:
        """Find the pronunciation/translation continuation tokens in a timed-lyrics response.

        Returns a dict with any of the keys `"pronunciation"`, `"translation"`
        and `"translation_source"` that the track offers.
        """

        for model in self.find_renderers(response, "timedLyricsModel"):
            if not isinstance(model, dict):
                continue

            data = model.get("lyricsData", {})
            if not isinstance(data, dict):
                continue

            found = {}

            for key, field_name in (
                ("pronunciation", "pronunciationContinuationToken"),
                ("translation", "translationContinuationToken"),
                ("translation_source", "translationSourceMessage"),
            ):
                value = data.get(field_name)
                if isinstance(value, str) and value:
                    found[key] = value

            return found

        return {}

    def parse_extended_lyrics(self, response: dict) -> list[str] | None:
        """Parse a pronunciation/translation continuation response into one string per vocal line."""

        items = (
            response.get("continuationContents", {})
            .get("musicLyricsContinuation", {})
            .get("lyricsTranslations", [])
        )

        if not isinstance(items, list) or not items:
            return None

        return [
            item.get("translatedLyricText", "") if isinstance(item, dict) else "" for item in items
        ]

    def merge_extended_lyrics(
        self,
        lyrics: Lyrics,
        pronunciation: list[str] | None = None,
        translation: list[str] | None = None,
    ) -> Lyrics:
        """Attach pronunciation/translation to a synced `Lyrics` in place.

        The continuation responses contain one entry per vocal line, so
        instrumental lines (e.g. "♪") are skipped when aligning. A list
        whose length doesn't match the vocal line count is ignored
        rather than risking misaligned lines.
        """

        vocal_lines = [line for line in lyrics.lines if not self.is_instrumental(line.text)]

        for name, values in (
            ("pronunciation", pronunciation),
            ("translation", translation),
        ):
            if values is None or len(values) != len(vocal_lines):
                continue

            for line, value in zip(vocal_lines, values, strict=True):
                setattr(line, name, value)

        return lyrics
