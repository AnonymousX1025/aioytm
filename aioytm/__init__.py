import logging

from .client import YTMusic
from .enums import LyricsFilter, LyricsMode, PlaylistFilter
from .exceptions import (
    HTTPError,
    InvalidResponseError,
    InvalidURLError,
    MusicSearchError,
    NetworkError,
    RateLimitedError,
)
from .models import (
    Album,
    AlbumDetails,
    AlbumResult,
    AlbumTrack,
    Artist,
    ArtistDetails,
    ArtistResult,
    LyricLine,
    Lyrics,
    PlaylistDetails,
    PlaylistResult,
    PlaylistTrack,
    Song,
)

__version__ = "0.1.1"

logging.getLogger(__name__).addHandler(logging.NullHandler())

__all__ = [
    "YTMusic",
    "Song",
    "Artist",
    "ArtistResult",
    "AlbumResult",
    "PlaylistResult",
    "PlaylistDetails",
    "PlaylistTrack",
    "ArtistDetails",
    "AlbumDetails",
    "AlbumTrack",
    "Album",
    "Lyrics",
    "LyricLine",
    "PlaylistFilter",
    "LyricsFilter",
    "LyricsMode",
    "MusicSearchError",
    "InvalidResponseError",
    "InvalidURLError",
    "NetworkError",
    "HTTPError",
    "RateLimitedError",
]
