from dataclasses import dataclass, field

from ..constants import BASE_URL
from .common import Artist, best_thumbnail, dataclass_to_dict
from .results import AlbumResult, ArtistResult, PlaylistResult
from .song import Song


@dataclass(slots=True)
class AlbumTrack(Song):
    """A `Song` as listed on an album page."""

    track_number: int | None = None
    available: bool = True


@dataclass(slots=True)
class AlbumDetails:
    """Full album/single/EP page returned by `YTMusic.get_album()`."""

    title: str
    id: str

    playlist_id: str | None = None
    type: str | None = None
    year: str | None = None
    artists: list[Artist] = field(default_factory=list)

    description: str | None = None

    track_count: int | None = None
    duration: str | None = None
    duration_seconds: int | None = None

    explicit: bool = False

    tracks: list[AlbumTrack] = field(default_factory=list)
    other_versions: list[AlbumResult] = field(default_factory=list)

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str:
        return f"{BASE_URL}/browse/{self.id}"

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
class ArtistDetails:
    """Full artist page returned by `YTMusic.get_artist()`."""

    name: str
    id: str

    description: str | None = None
    subscribers: str | None = None
    monthly_audience: str | None = None

    songs_playlist_id: str | None = None
    songs_browse_id: str | None = None
    songs_browse_params: str | None = None

    top_songs: list[Song] = field(default_factory=list)
    albums: list[AlbumResult] = field(default_factory=list)
    singles: list[AlbumResult] = field(default_factory=list)
    playlists: list[PlaylistResult] = field(default_factory=list)
    related_artists: list[ArtistResult] = field(default_factory=list)

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str:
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
class PlaylistTrack(Song):
    """A `Song` as listed in a playlist."""

    position: int = 0
    playlist_set_video_id: str | None = None
    available: bool = True


@dataclass(slots=True)
class PlaylistDetails:
    """A playlist page returned by `YTMusic.get_playlist()`."""

    title: str
    id: str

    description: str | None = None
    owner: Artist | None = None

    views: str | None = None
    year: str | None = None

    track_count: int | None = None
    duration: str | None = None
    duration_seconds: int | None = None

    tracks: list[PlaylistTrack] = field(default_factory=list)
    unavailable_count: int = 0
    complete: bool = False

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
