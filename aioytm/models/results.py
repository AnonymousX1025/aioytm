from dataclasses import dataclass, field

from ..constants import BASE_URL
from .common import Artist, best_thumbnail, dataclass_to_dict


@dataclass(slots=True)
class ArtistResult:
    """An artist returned by `YTMusic.search_artists()`."""

    name: str
    id: str | None = None
    subscribers: str | None = None
    monthly_audience: str | None = None

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str | None:
        if not self.id:
            return None

        prefix = "channel" if self.id.startswith("UC") else "browse"
        return f"{BASE_URL}/{prefix}/{self.id}"

    @property
    def thumbnail(self) -> str | None:
        return best_thumbnail(self.thumbnails)

    def to_dict(self) -> dict:
        data = dataclass_to_dict(self)

        data["thumbnail"] = self.thumbnail
        data["url"] = self.url

        return data


@dataclass(slots=True)
class AlbumResult:
    """An album, single or EP returned by `YTMusic.search_albums()`."""

    title: str
    id: str | None = None

    type: str | None = None
    year: str | None = None
    artists: list[Artist] = field(default_factory=list)

    playlist_id: str | None = None
    explicit: bool = False

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str | None:
        return f"{BASE_URL}/browse/{self.id}" if self.id else None

    @property
    def playlist_url(self) -> str | None:
        if not self.playlist_id:
            return None
        return f"{BASE_URL}/playlist?list={self.playlist_id}"

    @property
    def thumbnail(self) -> str | None:
        return best_thumbnail(self.thumbnails)

    def to_dict(self) -> dict:
        data = dataclass_to_dict(self)

        data["thumbnail"] = self.thumbnail
        data["url"] = self.url
        data["playlist_url"] = self.playlist_url

        return data


@dataclass(slots=True)
class PlaylistResult:
    """A playlist listed on an artist page."""

    title: str
    id: str

    owner: str | None = None
    owner_id: str | None = None
    views: str | None = None
    track_count: int | None = None
    category: str | None = None  # "featured" or "community" (search results only)

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str:
        return f"{BASE_URL}/playlist?list={self.id}"

    @property
    def thumbnail(self) -> str | None:
        return best_thumbnail(self.thumbnails)

    def to_dict(self) -> dict:
        data = dataclass_to_dict(self)

        data["thumbnail"] = self.thumbnail
        data["url"] = self.url

        return data
