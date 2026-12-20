from dataclasses import dataclass, field

from ..constants import BASE_URL
from .common import Album, Artist, best_thumbnail, dataclass_to_dict


@dataclass(slots=True)
class Song:
    title: str
    video_id: str

    artists: list[Artist] = field(default_factory=list)
    album: Album | None = None

    duration: str | None = None
    duration_seconds: int | None = None

    views: str | None = None
    video_type: str | None = None

    radio_id: str | None = None
    credits_id: str | None = None
    share_id: str | None = None

    explicit: bool = False

    thumbnails: list[dict] = field(default_factory=list, repr=False)

    @property
    def url(self) -> str:
        return f"{BASE_URL}/watch?v={self.video_id}"

    @property
    def radio_url(self) -> str | None:
        if not self.radio_id:
            return None
        return f"{self.url}&list={self.radio_id}"

    @property
    def thumbnail(self) -> str | None:
        """The largest available thumbnail URL, upgraded to full-res when possible."""

        return best_thumbnail(self.thumbnails)

    def to_dict(self) -> dict:
        data = dataclass_to_dict(self)

        data["thumbnail"] = self.thumbnail
        data["url"] = self.url
        data["radio_url"] = self.radio_url

        return data
