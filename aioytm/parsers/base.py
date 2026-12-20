import re
from collections.abc import Iterable, Iterator

from ..constants import BASE_URL
from ..models import Album, Artist

DURATION_PATTERN = re.compile(r"\d+(?::[0-5]\d){1,2}")

VIEWS_PATTERN = re.compile(
    r"([\d,]+(?:\.\d+)?\s*[KMBT]?)\s*(?:plays?|views?)",
    re.IGNORECASE,
)

TRACK_COUNT_PATTERN = re.compile(r"([\d,]+)\s+(?:songs?|tracks?)\b", re.IGNORECASE)

CONTINUATION_KEYS = (
    "nextContinuationData",
    "reloadContinuationData",
    "continuationCommand",
)

# Keys that `parse_song` reads from each row, collected in a single walk.
SONG_ROW_KEYS = frozenset(
    {
        "watchEndpoint",
        "browseEndpoint",
        "shareEntityEndpoint",
        "musicInlineBadgeRenderer",
    }
)

_CONTAINERS = (dict, list)


def _children(node):
    """(key, value) pairs of a dict, or (index, value) pairs of a list."""

    return iter(node.items()) if isinstance(node, dict) else enumerate(node)


class BaseParser:
    """Generic helpers for walking InnerTube "renderer" JSON trees."""

    BASE_URL = BASE_URL

    @staticmethod
    def find_renderers(data, renderer_name: str) -> Iterator:
        """Yield every value found anywhere under a key named `renderer_name`.

        Values are yielded in document (depth-first, pre-order) order, and
        a matched value is not searched for further matches of the same key.
        Walks with a stack of iterators rather than recursion, so very deep
        responses can't hit the recursion limit.
        """

        if not isinstance(data, _CONTAINERS):
            return

        stack = [_children(data)]

        while stack:
            for key, value in stack[-1]:
                if key == renderer_name:
                    yield value
                elif isinstance(value, _CONTAINERS):
                    stack.append(_children(value))
                    break
            else:
                stack.pop()

    @staticmethod
    def find_all(data, names: Iterable[str]) -> dict[str, list]:
        """Collect the values of several keys in one walk.

        Returns `{name: [values in document order]}` for every name (empty
        lists for names not found). Matched values are still searched for
        the *other* names, so the result equals calling `find_renderers`
        once per name.
        """

        names = frozenset(names)
        found: dict[str, list] = {name: [] for name in names}

        # Entries are (matched_key or None, value, keys to skip below here),
        # pushed in reverse so they pop in document order.
        empty: frozenset = frozenset()
        stack = [(None, data, empty)]
        pop = stack.pop
        push = stack.append

        while stack:
            matched, node, skip = pop()

            if matched is not None:
                found[matched].append(node)

                if not isinstance(node, _CONTAINERS):
                    continue

                skip = skip | {matched}

            if isinstance(node, dict):
                for key, value in reversed(node.items()):
                    if key in names and key not in skip:
                        push((key, value, skip))
                    elif isinstance(value, _CONTAINERS):
                        push((None, value, skip))

            elif isinstance(node, list):
                for value in reversed(node):
                    if isinstance(value, _CONTAINERS):
                        push((None, value, skip))

        return found

    @classmethod
    def first_of(cls, data, names: tuple[str, ...], predicate=None):
        """The first value (by priority of `names`) under any of `names`, in one walk.

        For each name only its first occurrence is considered, matching
        `next(find_renderers(data, name))`; `predicate` filters those.
        """

        found = cls.find_all(data, names)

        for name in names:
            values = found[name]

            if values and (predicate is None or predicate(values[0])):
                return values[0]

        return None

    @staticmethod
    def get_text(data) -> str:
        """Read a `{"simpleText": ...}` or `{"runs": [...]}` text node."""

        if isinstance(data, str):
            return data

        if not isinstance(data, dict):
            return ""

        if "simpleText" in data:
            return data["simpleText"]

        return "".join(run.get("text", "") for run in data.get("runs", []))

    @staticmethod
    def get_column_runs(renderer: dict, index: int) -> list:
        """Text runs for the `index`-th flex column of a list item renderer."""

        columns = renderer.get("flexColumns", [])

        if index >= len(columns):
            return []

        return (
            columns[index]
            .get("musicResponsiveListItemFlexColumnRenderer", {})
            .get("text", {})
            .get("runs", [])
        )

    @staticmethod
    def get_metadata_runs(renderer: dict) -> Iterator[dict]:
        """All text runs after the first flex column, plus any fixed columns.

        This is where artist / album / duration / view-count metadata
        normally lives for a list item renderer.
        """

        columns = renderer.get("flexColumns", [])[1:] + renderer.get("fixedColumns", [])

        for column in columns:
            for value in column.values():
                if isinstance(value, dict):
                    yield from value.get("text", {}).get("runs", [])

    @staticmethod
    def get_page_type(endpoint: dict) -> str | None:
        return (
            endpoint.get("browseEndpointContextSupportedConfigs", {})
            .get("browseEndpointContextMusicConfig", {})
            .get("pageType")
        )

    def extract_continuation(self, response: dict) -> str | None:
        """Find the next-page continuation token in a response, if any."""

        found = self.find_all(response, CONTINUATION_KEYS)

        for key in CONTINUATION_KEYS:
            for item in found[key]:
                if not isinstance(item, dict):
                    continue

                token = item.get("continuation") or item.get("token")

                if token:
                    return token

        return None

    def index_row(self, renderer: dict) -> dict[str, list]:
        """Everything `parse_song` needs from a row, gathered in a single walk."""

        return self.find_all(renderer, SONG_ROW_KEYS)

    def _values(self, renderer: dict, key: str, index: dict | None):
        return index[key] if index is not None else self.find_renderers(renderer, key)

    def get_video_id(self, renderer: dict, index: dict | None = None) -> str | None:
        video_id = renderer.get("playlistItemData", {}).get("videoId")

        if video_id:
            return video_id

        for endpoint in self._values(renderer, "watchEndpoint", index):
            if endpoint.get("videoId"):
                return endpoint["videoId"]

        return None

    def get_video_type(self, renderer: dict, index: dict | None = None) -> str | None:
        for endpoint in self._values(renderer, "watchEndpoint", index):
            video_type = (
                endpoint.get("watchEndpointMusicSupportedConfigs", {})
                .get("watchEndpointMusicConfig", {})
                .get("musicVideoType")
            )

            if video_type:
                return video_type

        return None

    def extract_radio_id(self, renderer: dict, index: dict | None = None) -> str | None:
        for endpoint in self._values(renderer, "watchEndpoint", index):
            playlist_id = endpoint.get("playlistId")

            if playlist_id and playlist_id.startswith("RD"):
                return playlist_id

        return None

    def extract_credits_id(self, renderer: dict, index: dict | None = None) -> str | None:
        for endpoint in self._values(renderer, "browseEndpoint", index):
            browse_id = endpoint.get("browseId")

            is_credits_page = self.get_page_type(endpoint) == "MUSIC_PAGE_TYPE_TRACK_CREDITS"

            if is_credits_page or (browse_id and browse_id.startswith("MPTC")):
                return browse_id

        return None

    def extract_share_id(self, renderer: dict, index: dict | None = None) -> str | None:
        for endpoint in self._values(renderer, "shareEntityEndpoint", index):
            for value in self.find_renderers(endpoint, "serializedShareEntity"):
                if isinstance(value, str) and value:
                    return value

        return None

    def extract_explicit(self, renderer: dict, index: dict | None = None) -> bool:
        for badge in self._values(renderer, "musicInlineBadgeRenderer", index):
            icon_type = badge.get("icon", {}).get("iconType", "")

            label = badge.get("accessibilityData", {}).get("accessibilityData", {}).get("label", "")

            if icon_type == "MUSIC_EXPLICIT_BADGE" or "explicit" in label.lower():
                return True

        return False

    @staticmethod
    def extract_thumbnails(renderer: dict) -> list[dict]:
        return (
            renderer.get("thumbnail", {})
            .get("musicThumbnailRenderer", {})
            .get("thumbnail", {})
            .get("thumbnails", [])
        )

    def artist_data(self, name: str, artist_id: str | None = None) -> Artist:
        url = None

        if artist_id:
            prefix = "channel" if artist_id.startswith("UC") else "browse"
            url = f"{self.BASE_URL}/{prefix}/{artist_id}"

        return Artist(name=name, id=artist_id, url=url)

    def album_data(self, name: str, album_id: str | None = None) -> Album:
        url = f"{self.BASE_URL}/browse/{album_id}" if album_id else None
        return Album(name=name, id=album_id, url=url)

    @staticmethod
    def duration_to_seconds(duration: str | None) -> int | None:
        if not duration:
            return None

        try:
            seconds = 0
            for part in duration.split(":"):
                seconds = seconds * 60 + int(part)
            return seconds
        except (ValueError, TypeError):
            return None

    @staticmethod
    def seconds_to_duration(seconds) -> str | None:
        try:
            seconds = int(seconds)
        except (ValueError, TypeError):
            return None

        if seconds < 0:
            return None

        hours, remaining = divmod(seconds, 3600)
        minutes, seconds = divmod(remaining, 60)

        if hours:
            return f"{hours}:{minutes:02d}:{seconds:02d}"

        return f"{minutes}:{seconds:02d}"

    @classmethod
    def normalize_views(cls, text: str) -> str | None:
        match = VIEWS_PATTERN.fullmatch(text.strip())

        if not match:
            return None

        count = match.group(1).replace(" ", "")
        return f"{count} views"

    @staticmethod
    def format_view_count(count) -> str | None:
        try:
            count = int(count)
        except (ValueError, TypeError):
            return None

        if count < 0:
            return None

        for divisor, suffix in (
            (1_000_000_000_000, "T"),
            (1_000_000_000, "B"),
            (1_000_000, "M"),
            (1_000, "K"),
        ):
            if count >= divisor:
                value = f"{count / divisor:.1f}".rstrip("0").rstrip(".")
                return f"{value}{suffix} views"

        return f"{count} views"

    def extract_views(self, renderer: dict) -> str | None:
        for run in self.get_metadata_runs(renderer):
            views = self.normalize_views(run.get("text", ""))

            if views:
                return views

        return None
