from .base import BaseParser
from .details import DetailsParser
from .lyrics import LyricsParser
from .results import ResultParser
from .songs import SongParser

__all__ = ["BaseParser", "SongParser", "LyricsParser", "ResultParser", "DetailsParser"]
