from ..exceptions import InvalidResponseError
from ..models import Song
from .base import DURATION_PATTERN, BaseParser


class SongParser(BaseParser):
    def parse_song(self, renderer: dict) -> Song | None:
        """Parse one `musicResponsiveListItemRenderer` into a `Song`.

        Returns `None` when the renderer doesn't look like a track at
        all (e.g. it's missing a title or video ID), so callers can
        skip it rather than fail the whole page.
        """

        title = "".join(run.get("text", "") for run in self.get_column_runs(renderer, 0))
        index = self.index_row(renderer)
        video_id = self.get_video_id(renderer, index)

        if not title or not video_id:
            return None

        artists = []
        seen_artist_ids = set()

        album = None
        duration = None

        for run in self.get_metadata_runs(renderer):
            text = run.get("text", "").strip()

            if not text or text in ("•", "&", ","):
                continue

            endpoint = run.get("navigationEndpoint", {}).get("browseEndpoint", {})
            browse_id = endpoint.get("browseId")
            page_type = self.get_page_type(endpoint)

            if page_type in ("MUSIC_PAGE_TYPE_ARTIST", "MUSIC_PAGE_TYPE_USER_CHANNEL"):
                identifier = browse_id or text

                if identifier in seen_artist_ids:
                    continue

                seen_artist_ids.add(identifier)
                artists.append(self.artist_data(text, browse_id))

            elif page_type == "MUSIC_PAGE_TYPE_ALBUM":
                album = self.album_data(text, browse_id)

            elif DURATION_PATTERN.fullmatch(text):
                duration = text

        return Song(
            title=title,
            video_id=video_id,
            artists=artists,
            album=album,
            duration=duration,
            duration_seconds=self.duration_to_seconds(duration),
            views=self.extract_views(renderer),
            video_type=self.get_video_type(renderer, index),
            radio_id=self.extract_radio_id(renderer, index),
            credits_id=self.extract_credits_id(renderer, index),
            share_id=self.extract_share_id(renderer, index),
            explicit=self.extract_explicit(renderer, index),
            thumbnails=self.extract_thumbnails(renderer),
        )

    def parse_player(self, response: dict) -> Song:
        """Parse a `/player` response (a single video's full metadata)."""

        details = response.get("videoDetails", {})

        title = details.get("title")
        video_id = details.get("videoId")

        if not title or not video_id:
            status = response.get("playabilityStatus", {})
            raise InvalidResponseError(status.get("reason") or "Video metadata unavailable")

        artists = []
        author = details.get("author")

        if author:
            artists.append(self.artist_data(author, details.get("channelId")))

        try:
            duration_seconds = int(details["lengthSeconds"])
        except (KeyError, ValueError, TypeError):
            duration_seconds = None

        return Song(
            title=title,
            video_id=video_id,
            artists=artists,
            duration=self.seconds_to_duration(duration_seconds),
            duration_seconds=duration_seconds,
            views=self.format_view_count(details.get("viewCount")),
            video_type=details.get("musicVideoType"),
            thumbnails=details.get("thumbnail", {}).get("thumbnails", []),
        )

    def parse_songs(self, response: dict) -> list[Song]:
        """Parse every song renderer found anywhere in a `/search` response."""

        songs = []
        seen_video_ids = set()

        for renderer in self.find_renderers(response, "musicResponsiveListItemRenderer"):
            song = self.parse_song(renderer)

            if song is None or song.video_id in seen_video_ids:
                continue

            seen_video_ids.add(song.video_id)
            songs.append(song)

        return songs
