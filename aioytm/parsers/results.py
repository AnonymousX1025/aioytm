import re

from ..models import AlbumResult, ArtistResult, PlaylistResult
from ..models.common import Artist
from .base import TRACK_COUNT_PATTERN, BaseParser

SUBSCRIBERS_PATTERN = re.compile(
    r"([\d,]+(?:\.\d+)?\s*[KMBT]?)\s*subscribers?",
    re.IGNORECASE,
)

AUDIENCE_PATTERN = re.compile(
    r"([\d,]+(?:\.\d+)?\s*[KMBT]?)\s*monthly\s+(?:audience|listeners?)",
    re.IGNORECASE,
)

YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")

ARTIST_PAGE_TYPES = ("MUSIC_PAGE_TYPE_ARTIST", "MUSIC_PAGE_TYPE_USER_CHANNEL")

RELEASE_TYPES = ("album", "single", "ep")

SEPARATORS = ("•", "&", ",")

PLAYLIST_LABELS = ("playlist", "featured playlist", "community playlist")


class ResultParser(BaseParser):
    """Parses artist and album items from filtered `/search` responses."""

    @staticmethod
    def first_value(data, key: str):
        return next(BaseParser.find_renderers(data, key), None)

    def _get_browse_endpoint(self, renderer: dict) -> dict:
        return renderer.get("navigationEndpoint", {}).get("browseEndpoint", {})

    def _get_title(self, renderer: dict) -> str:
        return "".join(run.get("text", "") for run in self.get_column_runs(renderer, 0)).strip()

    def artists_from_runs(self, runs: list) -> list[Artist]:
        """Artists linked from a list of text runs.

        "Various Artists" has no artist page, so it is kept without an ID.
        """

        artists = []
        seen = set()

        for run in runs:
            name = run.get("text", "").strip()

            if not name or name in SEPARATORS:
                continue

            endpoint = run.get("navigationEndpoint", {}).get("browseEndpoint", {})
            browse_id = endpoint.get("browseId")

            if name.lower() == "various artists":
                browse_id = None

            elif self.get_page_type(endpoint) not in ARTIST_PAGE_TYPES:
                continue

            key = browse_id or name.lower()

            if key in seen:
                continue

            seen.add(key)
            artists.append(self.artist_data(name, browse_id))

        return artists

    @staticmethod
    def release_type(runs: list) -> str | None:
        """The "Album", "Single" or "EP" label from a subtitle's text runs."""

        for run in runs:
            text = run.get("text", "").strip()

            if text.lower() in RELEASE_TYPES:
                return text if text.upper() == "EP" else text.capitalize()

        return None

    @staticmethod
    def release_year(runs: list) -> str | None:
        text = "".join(run.get("text", "") for run in runs)
        match = YEAR_PATTERN.search(text)
        return match.group() if match else None

    def parse_artist(self, renderer: dict) -> ArtistResult | None:
        """Parse one `musicResponsiveListItemRenderer` into an `ArtistResult`.

        Returns `None` when the renderer isn't an artist page link.
        """

        endpoint = self._get_browse_endpoint(renderer)

        if self.get_page_type(endpoint) not in ARTIST_PAGE_TYPES:
            return None

        name = self._get_title(renderer)
        artist_id = endpoint.get("browseId")

        if not name or not artist_id:
            return None

        subscribers = None
        monthly_audience = None

        for run in self.get_metadata_runs(renderer):
            text = run.get("text", "")

            if subscribers is None:
                match = SUBSCRIBERS_PATTERN.search(text)
                subscribers = match.group(1).strip() if match else None

            if monthly_audience is None:
                match = AUDIENCE_PATTERN.search(text)
                monthly_audience = match.group(1).strip() if match else None

        return ArtistResult(
            name=name,
            id=artist_id,
            subscribers=subscribers,
            monthly_audience=monthly_audience,
            thumbnails=self.extract_thumbnails(renderer),
        )

    def parse_artists(self, response: dict) -> list[ArtistResult]:
        results = []
        seen_ids = set()

        for renderer in self.find_renderers(response, "musicResponsiveListItemRenderer"):
            artist = self.parse_artist(renderer)

            if artist is None or artist.id in seen_ids:
                continue

            seen_ids.add(artist.id)
            results.append(artist)

        return results

    def parse_album(self, renderer: dict) -> AlbumResult | None:
        """Parse one `musicResponsiveListItemRenderer` into an `AlbumResult`.

        Returns `None` when the renderer isn't an album page link.
        """

        endpoint = self._get_browse_endpoint(renderer)
        album_id = endpoint.get("browseId")

        if not album_id:
            return None

        if self.get_page_type(endpoint) != "MUSIC_PAGE_TYPE_ALBUM" and not album_id.startswith(
            "MPRE"
        ):
            return None

        title = self._get_title(renderer)

        if not title:
            return None

        runs = self.get_column_runs(renderer, 1)

        playlist_id = self.first_value(renderer.get("overlay", {}), "playlistId")

        return AlbumResult(
            title=title,
            id=album_id,
            type=self.release_type(runs),
            year=self.release_year(runs),
            artists=self.artists_from_runs(runs),
            playlist_id=playlist_id if isinstance(playlist_id, str) else None,
            explicit=self.extract_explicit(renderer),
            thumbnails=self.extract_thumbnails(renderer),
        )

    def parse_albums(self, response: dict) -> list[AlbumResult]:
        results = []
        seen_ids = set()

        for renderer in self.find_renderers(response, "musicResponsiveListItemRenderer"):
            album = self.parse_album(renderer)

            if album is None or album.id in seen_ids:
                continue

            seen_ids.add(album.id)
            results.append(album)

        return results

    def parse_playlist(self, renderer: dict, category: str | None = None) -> PlaylistResult | None:
        """Parse one `musicResponsiveListItemRenderer` into a `PlaylistResult`.

        Returns `None` when the renderer isn't a playlist link.
        """

        browse_id = self._get_browse_endpoint(renderer).get("browseId")

        if not browse_id:
            for run in self.get_column_runs(renderer, 0):
                candidate = (
                    run.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId")
                )

                if candidate and candidate.startswith("VL"):
                    browse_id = candidate
                    break

        if not browse_id or not browse_id.startswith("VL"):
            return None

        title = self._get_title(renderer)

        if not title:
            return None

        owner = None
        owner_id = None
        views = None
        track_count = None

        runs = self.get_column_runs(renderer, 1)

        for run in runs:
            candidate = run.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId")

            if candidate and candidate.startswith("UC"):
                owner = run.get("text", "").strip()
                owner_id = candidate
                break

        subtitle = "".join(run.get("text", "") for run in runs)

        for part in (part.strip() for part in subtitle.split("•")):
            lower = part.lower()

            if not part or lower in PLAYLIST_LABELS:
                continue

            if "view" in lower:
                views = part

            elif count := TRACK_COUNT_PATTERN.fullmatch(part):
                track_count = int(count.group(1).replace(",", ""))

            elif not owner:
                owner = part

        return PlaylistResult(
            title=title,
            id=browse_id.removeprefix("VL"),
            owner=owner,
            owner_id=owner_id,
            views=views,
            track_count=track_count,
            category=category,
            thumbnails=self.extract_thumbnails(renderer),
        )

    def parse_playlists(self, response: dict, category: str | None = None) -> list[PlaylistResult]:
        results = []
        seen_ids = set()

        for renderer in self.find_renderers(response, "musicResponsiveListItemRenderer"):
            playlist = self.parse_playlist(renderer, category)

            if playlist is None or playlist.id in seen_ids:
                continue

            seen_ids.add(playlist.id)
            results.append(playlist)

        return results
