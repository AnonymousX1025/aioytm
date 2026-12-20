import re
from dataclasses import fields

from ..exceptions import InvalidResponseError
from ..models import (
    AlbumDetails,
    AlbumResult,
    AlbumTrack,
    ArtistDetails,
    ArtistResult,
    PlaylistDetails,
    PlaylistResult,
    PlaylistTrack,
    Song,
)
from .base import TRACK_COUNT_PATTERN
from .results import AUDIENCE_PATTERN, SUBSCRIBERS_PATTERN, ResultParser
from .songs import SongParser

ALBUM_HEADERS = (
    "musicResponsiveHeaderRenderer",
    "musicDetailHeaderRenderer",
    "musicEditablePlaylistDetailHeaderRenderer",
)

ARTIST_HEADERS = (
    "musicImmersiveHeaderRenderer",
    "musicVisualHeaderRenderer",
    "musicHeaderRenderer",
)

RELATED_TITLES = (
    "related artists",
    "similar artists",
    "fans might also like",
    "fans also like",
    "you might also like",
)

DURATION_WORDS_PATTERN = re.compile(
    r"\b(?:minutes?|hours?|seconds?|mins?|hrs?|secs?)\b", re.IGNORECASE
)

PLAYLIST_HEADERS = (
    "musicResponsiveHeaderRenderer",
    "musicDetailHeaderRenderer",
    "musicVisualHeaderRenderer",
)

PLAYLIST_SHELVES = (
    "musicPlaylistShelfRenderer",
    "musicPlaylistShelfContinuation",
    "musicShelfRenderer",
    "musicShelfContinuation",
)

OWNER_SKIP_LABELS = ("playlist", "album", "public", "private", "unlisted")

PLAYLIST_COUNT_WORDS = re.compile(r"\b(?:songs?|views?|tracks?|videos?)\b", re.IGNORECASE)

PLAYLIST_DURATION_PATTERN = re.compile(r"\b(?:hours?|minutes?|hrs?|mins?|days?)\b", re.IGNORECASE)

TRACK_COUNT_ANY = re.compile(r"([\d,]+)\s+(?:songs?|tracks?|videos?)\b", re.IGNORECASE)

GREY_OUT = "MUSIC_ITEM_RENDERER_DISPLAY_POLICY_GREY_OUT"

FIXED_DURATION_PATTERN = re.compile(r"\d+(?::\d{2}){1,2}")
VIEWS_WORD_PATTERN = re.compile(r"\bviews?\b", re.IGNORECASE)
YEAR_ONLY_PATTERN = re.compile(r"\d{4}")

# Field names copied from a parsed `Song` into `AlbumTrack`/`PlaylistTrack`.
SONG_FIELDS = tuple(f.name for f in fields(Song))

SECTION_FIELDS = {
    "albums": "albums",
    "singles": "singles",
    "playlists": "playlists",
}


class DetailsParser(ResultParser):
    """Parses artist and album pages from `/browse` responses."""

    def __init__(self):
        self.song_parser = SongParser()

    # ---------------- shared helpers ----------------

    def _first_dict(self, data, keys: tuple) -> dict:
        """The first non-empty dict under `keys` (in priority order), in one walk."""

        value = self.first_of(data, keys, lambda item: isinstance(item, dict) and bool(item))
        return value or {}

    def _thumbnails(self, data) -> list[dict]:
        value = self.first_value(data, "thumbnails")
        return value if isinstance(value, list) else []

    def _description(self, header: dict) -> str | None:
        text = self.get_text(header.get("description", {}))

        if not text:
            shelf = self.first_value(header, "musicDescriptionShelfRenderer") or {}
            text = self.get_text(shelf.get("description", {}))

        return text or None

    @staticmethod
    def _split(text: str) -> list[str]:
        return [part.strip() for part in text.split("•")]

    def parse_two_row_album(
        self, renderer: dict, default_type: str | None = None
    ) -> AlbumResult | None:
        """Parse a `musicTwoRowItemRenderer` into an `AlbumResult`."""

        endpoint = renderer.get("navigationEndpoint", {}).get("browseEndpoint", {})
        album_id = endpoint.get("browseId")

        if not album_id or not album_id.startswith("MPRE"):
            return None

        title = self.get_text(renderer.get("title", {})).strip()

        if not title:
            return None

        runs = renderer.get("subtitle", {}).get("runs", [])

        playlist_id = self.first_value(renderer.get("thumbnailOverlay", {}), "playlistId")

        return AlbumResult(
            title=title,
            id=album_id,
            type=self.release_type(runs) or default_type,
            year=self.release_year(runs),
            artists=self.artists_from_runs(runs),
            playlist_id=playlist_id if isinstance(playlist_id, str) else None,
            explicit=self.extract_explicit(renderer),
            thumbnails=self.extract_thumbnails(renderer) or self._thumbnails(renderer),
        )

    def parse_discography(
        self, response: dict, default_type: str | None = None
    ) -> list[AlbumResult]:
        """Every album/single/EP in an expanded artist section."""

        results = []
        seen = set()

        for renderer in self.find_renderers(response, "musicTwoRowItemRenderer"):
            album = self.parse_two_row_album(renderer, default_type)

            if album is None or album.id in seen:
                continue

            seen.add(album.id)
            results.append(album)

        return results

    def parse_playlist_item(self, renderer: dict) -> PlaylistResult | None:
        endpoint = renderer.get("navigationEndpoint", {}).get("browseEndpoint", {})
        browse_id = endpoint.get("browseId")

        if not browse_id or not browse_id.startswith("VL"):
            return None

        title = self.get_text(renderer.get("title", {})).strip()

        if not title:
            return None

        parts = self._split(self.get_text(renderer.get("subtitle", {})))

        owner = None

        if len(parts) > 1 and "view" not in parts[1].lower():
            owner = parts[1]

        views = next((part for part in parts if "views" in part.lower()), None)

        return PlaylistResult(
            title=title,
            id=browse_id.removeprefix("VL"),
            owner=owner,
            views=views,
            thumbnails=self._thumbnails(renderer),
        )

    def parse_playlist_items(self, response: dict) -> list[PlaylistResult]:
        """Every playlist in an expanded artist section."""

        results = []
        seen = set()

        for renderer in self.find_renderers(response, "musicTwoRowItemRenderer"):
            playlist = self.parse_playlist_item(renderer)

            if playlist is None or playlist.id in seen:
                continue

            seen.add(playlist.id)
            results.append(playlist)

        return results

    def parse_related_artist(self, renderer: dict) -> ArtistResult | None:
        endpoint = renderer.get("navigationEndpoint", {}).get("browseEndpoint", {})
        artist_id = endpoint.get("browseId")
        name = self.get_text(renderer.get("title", {})).strip()

        if not artist_id or not name:
            return None

        subtitle = self.get_text(renderer.get("subtitle", {}))

        subscribers = SUBSCRIBERS_PATTERN.search(subtitle)
        audience = AUDIENCE_PATTERN.search(subtitle)

        return ArtistResult(
            name=name,
            id=artist_id,
            subscribers=subscribers.group(1).strip() if subscribers else None,
            monthly_audience=audience.group(1).strip() if audience else None,
            thumbnails=self._thumbnails(renderer),
        )

    # ---------------- album page ----------------

    def parse_album_page(self, response: dict, browse_id: str) -> AlbumDetails:
        header = self._first_dict(response, ALBUM_HEADERS)

        if not header:
            raise InvalidResponseError("Unrecognized album response")

        title = self.get_text(header.get("title", {})).strip()

        if not title:
            raise InvalidResponseError("Album response has no title")

        subtitle_runs = header.get("subtitle", {}).get("runs", [])
        second_subtitle = self.get_text(header.get("secondSubtitle", {}))

        artists = self.artists_from_runs(subtitle_runs)

        if not artists:
            artists = self.artists_from_runs(header.get("straplineTextOne", {}).get("runs", []))

        album_ref = self.album_data(title, browse_id)
        album_thumbnails = self._thumbnails(header.get("thumbnail", header))

        tracks = self._parse_album_tracks(response, album_ref, artists, album_thumbnails)

        playlist_id = self._album_playlist_id(response, header)

        count_match = TRACK_COUNT_PATTERN.search(second_subtitle)
        track_count = int(count_match.group(1).replace(",", "")) if count_match else None

        duration = next(
            (part for part in self._split(second_subtitle) if DURATION_WORDS_PATTERN.search(part)),
            None,
        )

        duration_seconds = (
            sum(track.duration_seconds for track in tracks)
            if tracks and all(track.duration_seconds is not None for track in tracks)
            else None
        )

        return AlbumDetails(
            title=title,
            id=browse_id,
            playlist_id=playlist_id,
            type=self.release_type(subtitle_runs),
            year=self.release_year(subtitle_runs),
            artists=artists,
            description=self._description(header),
            track_count=track_count if track_count is not None else len(tracks),
            duration=duration,
            duration_seconds=duration_seconds,
            explicit=self.extract_explicit(header) or any(t.explicit for t in tracks),
            tracks=tracks,
            other_versions=self._parse_other_versions(response),
            thumbnails=album_thumbnails,
        )

    def _album_playlist_id(self, response: dict, header: dict) -> str | None:
        playlist_id = None

        for button in self.find_renderers(header, "musicPlayButtonRenderer"):
            playlist_id = self.first_value(button, "playlistId")

            if playlist_id:
                break

        if not playlist_id:
            for button in self.find_renderers(header, "buttonRenderer"):
                if button.get("icon", {}).get("iconType") == "PLAY_ARROW":
                    playlist_id = self.first_value(button, "playlistId")

                    if playlist_id:
                        break

        if not playlist_id:
            for shelf in self.find_renderers(response, "musicPlaylistShelfRenderer"):
                playlist_id = shelf.get("playlistId")

                if playlist_id:
                    break

        if isinstance(playlist_id, str) and playlist_id:
            return playlist_id.removeprefix("VL")

        return None

    def _parse_album_tracks(
        self,
        response: dict,
        album,
        album_artists: list,
        album_thumbnails: list[dict],
    ) -> list[AlbumTrack]:
        tracks = []
        seen = set()
        shelves = self.find_all(response, ("musicShelfRenderer", "musicPlaylistShelfRenderer"))

        for shelf_type in ("musicShelfRenderer", "musicPlaylistShelfRenderer"):
            for shelf in shelves[shelf_type]:
                for item in shelf.get("contents", []):
                    renderer = item.get("musicResponsiveListItemRenderer")

                    if not renderer:
                        continue

                    song = self.song_parser.parse_song(renderer)

                    # The same row can be reachable from both shelf types.
                    if song is None or song.video_id in seen:
                        continue

                    seen.add(song.video_id)
                    values = {name: getattr(song, name) for name in SONG_FIELDS}

                    # Album pages don't repeat these on every row.
                    values["album"] = album
                    values["artists"] = values["artists"] or list(album_artists)
                    values["thumbnails"] = values["thumbnails"] or list(album_thumbnails)

                    if values["duration"] is None:
                        duration = self._fixed_column_duration(renderer)
                        values["duration"] = duration
                        values["duration_seconds"] = self.duration_to_seconds(duration)

                    index = self.get_text(renderer.get("index", {})).strip()

                    tracks.append(
                        AlbumTrack(
                            **values,
                            track_number=int(index) if index.isdigit() else len(tracks) + 1,
                            available=renderer.get("musicItemRendererDisplayPolicy") != GREY_OUT,
                        )
                    )

        return tracks

    def _fixed_column_duration(self, renderer: dict) -> str | None:
        for column in renderer.get("fixedColumns", []):
            text = self.get_text(
                column.get("musicResponsiveListItemFixedColumnRenderer", {}).get("text", {})
            )

            if FIXED_DURATION_PATTERN.fullmatch(text):
                return text

        return None

    def _parse_other_versions(self, response: dict) -> list[AlbumResult]:
        versions = []
        seen = set()

        for carousel in self.find_renderers(response, "musicCarouselShelfRenderer"):
            header = carousel.get("header", {}).get("musicCarouselShelfBasicHeaderRenderer", {})
            title = self.get_text(header.get("title", {}))

            if "version" not in title.lower():
                continue

            for renderer in self.find_renderers(carousel, "musicTwoRowItemRenderer"):
                album = self.parse_two_row_album(renderer)

                if album is None or album.id in seen:
                    continue

                seen.add(album.id)
                versions.append(album)

        return versions

    # ---------------- artist page ----------------

    @staticmethod
    def classify_section(title: str) -> str | None:
        """Map an artist-page carousel title to one of our section names."""

        title = title.lower().strip()

        if title == "albums":
            return "albums"

        if "single" in title or "ep" in title.split():
            return "singles"

        if title.startswith("playlists by"):
            return "playlists"

        if any(word in title for word in RELATED_TITLES):
            return "related_artists"

        return None

    def _section_title(self, carousel: dict) -> str:
        header = carousel.get("header", {}).get("musicCarouselShelfBasicHeaderRenderer", {})
        return self.get_text(header.get("title", {}))

    def parse_artist_page(self, response: dict, browse_id: str) -> ArtistDetails:
        header = self._first_dict(response.get("header", {}), ARTIST_HEADERS)

        if not header:
            raise InvalidResponseError("Unrecognized artist response")

        name = self.get_text(header.get("title", {})).strip()

        if not name:
            raise InvalidResponseError("Artist response has no name")

        description = self._description(header)

        if not description:
            shelf = self.first_value(response, "musicDescriptionShelfRenderer") or {}
            description = self.get_text(shelf.get("description", {})) or None

        subscribers = None

        for key in ("subscriberCountText", "subscriberCountWithSubscribeText"):
            text = self.get_text(self.first_value(header, key) or {})

            if text:
                match = SUBSCRIBERS_PATTERN.search(text)
                subscribers = match.group(1).strip() if match else text
                break

        audience_text = self.get_text(self.first_value(header, "monthlyListenerCount") or {})
        audience_match = AUDIENCE_PATTERN.search(audience_text)
        monthly_audience = (
            audience_match.group(1).strip() if audience_match else audience_text or None
        )

        details = ArtistDetails(
            name=name,
            id=browse_id,
            description=description,
            subscribers=subscribers,
            monthly_audience=monthly_audience,
            thumbnails=self._thumbnails(header),
        )

        self._parse_top_songs(response, details)
        self._parse_artist_sections(response, details)

        return details

    def _parse_top_songs(self, response: dict, details: ArtistDetails) -> None:
        seen = set()

        for shelf in self.find_renderers(response, "musicShelfRenderer"):
            title = self.get_text(shelf.get("title", {})).lower().strip()

            if title not in ("songs", "top songs"):
                continue

            if not details.songs_playlist_id:
                self._read_songs_endpoint(shelf, details)

            for renderer in self.find_renderers(shelf, "musicResponsiveListItemRenderer"):
                song = self.song_parser.parse_song(renderer)

                if song is None or song.video_id in seen:
                    continue

                seen.add(song.video_id)
                details.top_songs.append(song)

    def _read_songs_endpoint(self, shelf: dict, details: ArtistDetails) -> None:
        sources = [shelf.get("title", {})]
        sources += [shelf.get(key, {}) for key in ("bottomEndpoint", "moreContentButton")]

        for source in sources:
            for endpoint in self.find_renderers(source, "browseEndpoint"):
                browse_id = endpoint.get("browseId")

                if browse_id and browse_id.startswith("VL"):
                    details.songs_browse_id = browse_id
                    details.songs_playlist_id = browse_id.removeprefix("VL")
                    details.songs_browse_params = endpoint.get("params")
                    return

    def _parse_artist_sections(self, response: dict, details: ArtistDetails) -> None:
        seen: dict[str, set] = {}

        for carousel in self.find_renderers(response, "musicCarouselShelfRenderer"):
            target = self.classify_section(self._section_title(carousel))

            if target is None:
                continue

            for renderer in self.find_renderers(carousel, "musicTwoRowItemRenderer"):
                if target in ("albums", "singles"):
                    item = self.parse_two_row_album(
                        renderer, "Album" if target == "albums" else "Single"
                    )
                elif target == "playlists":
                    item = self.parse_playlist_item(renderer)
                else:
                    item = self.parse_related_artist(renderer)

                if item is None:
                    continue

                section_seen = seen.setdefault(target, set())

                if item.id not in section_seen:
                    section_seen.add(item.id)
                    getattr(details, target).append(item)

    def parse_more_endpoints(self, response: dict) -> dict[str, dict]:
        """ "Show all" endpoints for the albums, singles and playlists sections.

        Returns `{section: {"browse_id", "params", "click_tracking"}}`.
        """

        found = {}

        for carousel in self.find_renderers(response, "musicCarouselShelfRenderer"):
            target = self.classify_section(self._section_title(carousel))

            if target not in SECTION_FIELDS or target in found:
                continue

            header = carousel.get("header", {}).get("musicCarouselShelfBasicHeaderRenderer", {})
            navigation = self.first_value(header.get("moreContentButton", {}), "navigationEndpoint")

            if not isinstance(navigation, dict):
                continue

            endpoint = navigation.get("browseEndpoint", {})
            browse_id = endpoint.get("browseId")

            if browse_id:
                found[target] = {
                    "browse_id": browse_id,
                    "params": endpoint.get("params"),
                    "click_tracking": navigation.get("clickTrackingParams"),
                }

        return found

    # ---------------- playlist page ----------------

    def parse_playlist_header(self, response: dict, playlist_id: str) -> PlaylistDetails:
        """Parse a playlist's title, owner, stats and artwork (no tracks)."""

        found = self.find_all(response, (*PLAYLIST_HEADERS, "microformatDataRenderer"))

        header = next(
            (
                found[key][0]
                for key in PLAYLIST_HEADERS
                if found[key] and isinstance(found[key][0], dict) and found[key][0]
            ),
            {},
        )
        microformat = next(iter(found["microformatDataRenderer"]), None) or {}

        title = self.get_text(header.get("title", {})).strip() or microformat.get("title")

        if not title:
            raise InvalidResponseError("Unrecognized playlist response")

        subtitle = self.get_text(header.get("subtitle", {}))
        second_subtitle = self.get_text(header.get("secondSubtitle", {}))
        strapline = self.get_text(header.get("straplineTextOne", {}))

        description = self._description(header)

        if not description:
            shelf = self.first_value(response, "musicDescriptionShelfRenderer") or {}
            description = self.get_text(shelf.get("description", {})) or None

        if not description:
            description = microformat.get("description") or None

        combined = " • ".join(text for text in (subtitle, second_subtitle) if text)
        parts = [part.strip() for part in combined.split("•")]

        count_match = TRACK_COUNT_ANY.search(combined)

        views = next((part for part in parts if VIEWS_WORD_PATTERN.search(part)), None)
        duration = next((part for part in parts if PLAYLIST_DURATION_PATTERN.search(part)), None)
        year = next((part for part in parts if YEAR_ONLY_PATTERN.fullmatch(part)), None)

        thumbnails = self._thumbnails(header.get("thumbnail", {})) or self._thumbnails(
            microformat.get("thumbnail", {})
        )

        return PlaylistDetails(
            title=title,
            id=playlist_id,
            description=description,
            owner=self._playlist_owner(header, microformat, strapline, subtitle),
            views=views,
            year=year,
            track_count=int(count_match.group(1).replace(",", "")) if count_match else None,
            duration=duration,
            thumbnails=thumbnails,
        )

    def _playlist_owner(self, header: dict, microformat: dict, strapline: str, subtitle: str):
        # A linked channel in the header is the most reliable source.
        for field_name in ("straplineTextOne", "subtitle"):
            for run in header.get(field_name, {}).get("runs", []):
                browse_id = (
                    run.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId")
                )
                name = run.get("text", "").strip()

                if name and browse_id and browse_id.startswith("UC"):
                    return self.artist_data(name, browse_id)

        facepile = header.get("facepile", {}).get("avatarStackViewModel", {})
        name = (facepile.get("text", {}).get("content") or "").strip()

        if name:
            endpoint = (
                facepile.get("rendererContext", {})
                .get("commandContext", {})
                .get("onTap", {})
                .get("innertubeCommand", {})
                .get("browseEndpoint", {})
            )
            return self.artist_data(name, endpoint.get("browseId"))

        description = microformat.get("description") or ""

        if description.startswith("Playlist •"):
            name = description.split("•", 1)[1].strip()

            if name:
                return self.artist_data(name, None)

        if strapline.strip():
            return self.artist_data(strapline.strip(), None)

        for part in (part.strip() for part in subtitle.split("•")):
            if (
                part
                and part.lower() not in OWNER_SKIP_LABELS
                and not YEAR_ONLY_PATTERN.fullmatch(part)
                and not PLAYLIST_COUNT_WORDS.search(part)
            ):
                return self.artist_data(part, None)

        return None

    def get_playlist_shelf(self, response: dict) -> dict:
        """The shelf holding the track rows, from a page or a continuation response."""

        for shelf_type in PLAYLIST_SHELVES:
            for shelf in self.find_renderers(response, shelf_type):
                contents = shelf.get("contents", [])

                if any(
                    isinstance(item, dict) and "musicResponsiveListItemRenderer" in item
                    for item in contents
                ):
                    return shelf

        for action in self.find_renderers(response, "appendContinuationItemsAction"):
            contents = action.get("continuationItems", [])

            if contents:
                return {"contents": contents}

        return {}

    def parse_playlist_tracks(
        self, shelf: dict, position: int = 0
    ) -> tuple[list[PlaylistTrack], int, int]:
        """Parse a shelf's rows.

        Returns `(tracks, unavailable_count, last_position)`. Rows with no
        video ID (deleted or private videos) can't be played, so they are
        counted but not returned; they still use up a position number.
        """

        tracks = []
        unavailable = 0

        for item in shelf.get("contents", []):
            renderer = (
                item.get("musicResponsiveListItemRenderer") if isinstance(item, dict) else None
            )

            if not renderer:
                continue

            position += 1
            song = self.song_parser.parse_song(renderer)

            if song is None:
                unavailable += 1
                continue

            values = {name: getattr(song, name) for name in SONG_FIELDS}

            if values["duration"] is None:
                duration = self._fixed_column_duration(renderer)
                values["duration"] = duration
                values["duration_seconds"] = self.duration_to_seconds(duration)

            tracks.append(
                PlaylistTrack(
                    **values,
                    position=position,
                    playlist_set_video_id=renderer.get("playlistItemData", {}).get(
                        "playlistSetVideoId"
                    ),
                    available=renderer.get("musicItemRendererDisplayPolicy") != GREY_OUT,
                )
            )

        return tracks, unavailable, position

    def playlist_continuation(self, shelf: dict) -> dict | None:
        """Find the "next page" token of a shelf.

        Returns `{"token", "click_tracking", "type"}` where `type` is
        `"legacy"` (token sent as URL params) or `"command"` (token sent
        in the body), or `None` on the last page.
        """

        for continuation in shelf.get("continuations", []):
            data = continuation.get("nextContinuationData", {})
            token = data.get("continuation")

            if token:
                return {
                    "token": token,
                    "click_tracking": data.get("clickTrackingParams"),
                    "type": "legacy",
                }

        for item in shelf.get("contents", []):
            renderer = item.get("continuationItemRenderer", {}) if isinstance(item, dict) else {}

            if not renderer:
                continue

            endpoint = renderer.get("continuationEndpoint", {})
            command = self.first_value(endpoint, "continuationCommand") or {}
            token = command.get("token")

            if token:
                return {
                    "token": token,
                    "click_tracking": endpoint.get("clickTrackingParams"),
                    "type": "command",
                }

        return None
