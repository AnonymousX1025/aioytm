import re
from dataclasses import dataclass, fields, is_dataclass
from urllib.parse import urlsplit

_GOOGLEUSERCONTENT_SIZE_PATTERN = re.compile(r"=w\d+-h\d+[^?]*")


def best_thumbnail(thumbnails: list[dict]) -> str | None:
    """The largest thumbnail URL, upgraded to full-res when possible."""

    best = None
    best_area = -1

    for item in thumbnails:
        if not item.get("url"):
            continue

        area = item.get("width", 0) * item.get("height", 0)

        if area > best_area:
            best, best_area = item, area

    if best is None:
        return None

    url = best["url"]
    host = urlsplit(url).hostname or ""

    if host == "googleusercontent.com" or host.endswith(".googleusercontent.com"):
        url = _GOOGLEUSERCONTENT_SIZE_PATTERN.sub("=s0", url)

    return url


def _serialize(value):
    to_dict = getattr(value, "to_dict", None)

    if to_dict is not None:
        return to_dict()

    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _serialize(getattr(value, f.name)) for f in fields(value)}

    if isinstance(value, list):
        return [_serialize(item) for item in value]

    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}

    return value


def dataclass_to_dict(obj, exclude: tuple[str, ...] = ("thumbnails",)) -> dict:
    """Shallow-walk a dataclass into plain data, converting each value once.

    Unlike `dataclasses.asdict()` followed by re-serializing nested
    lists, every nested object is visited exactly one time.
    """

    return {f.name: _serialize(getattr(obj, f.name)) for f in fields(obj) if f.name not in exclude}


@dataclass(slots=True)
class Artist:
    name: str
    id: str | None = None
    url: str | None = None


@dataclass(slots=True)
class Album:
    name: str
    id: str | None = None
    url: str | None = None
