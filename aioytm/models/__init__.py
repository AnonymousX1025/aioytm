from .common import Album, Artist
from .details import (
    AlbumDetails,
    AlbumTrack,
    ArtistDetails,
    PlaylistDetails,
    PlaylistTrack,
)
from .lyrics import LyricLine, Lyrics
from .results import AlbumResult, ArtistResult, PlaylistResult
from .song import Song

__all__ = [
    "Song",
    "Artist",
    "Album",
    "ArtistResult",
    "AlbumResult",
    "PlaylistResult",
    "ArtistDetails",
    "AlbumDetails",
    "AlbumTrack",
    "PlaylistDetails",
    "PlaylistTrack",
    "Lyrics",
    "LyricLine",
]
