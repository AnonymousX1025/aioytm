import re
from urllib.parse import parse_qs, urlsplit

from ..constants import VIDEO_ID_LENGTH
from ..exceptions import InvalidURLError

VIDEO_ID_PATTERN = re.compile(rf"^[A-Za-z0-9_-]{{{VIDEO_ID_LENGTH}}}$")

YOUTUBE_HOSTS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be",
    }
)

_SCHEMELESS_HOST_PATTERN = re.compile(
    r"^(?:(?:www|music|m)\.)?youtube\.com/|^(?:www\.)?youtu\.be/",
    re.IGNORECASE,
)

_VIDEO_PATH_PREFIXES = frozenset({"shorts", "live", "embed", "v"})


def is_youtube_url(value: str) -> bool:
    if re.match(r"^https?://", value, re.IGNORECASE):
        return True

    return bool(_SCHEMELESS_HOST_PATTERN.match(value))


def extract_video_id(value: str) -> str | None:
    value = value.strip()

    if VIDEO_ID_PATTERN.fullmatch(value):
        return value

    if not is_youtube_url(value):
        return None

    url = value if re.match(r"^https?://", value, re.IGNORECASE) else f"https://{value}"

    try:
        parsed = urlsplit(url)
    except ValueError as error:
        raise InvalidURLError("Invalid URL") from error

    host = (parsed.hostname or "").lower()

    if host not in YOUTUBE_HOSTS:
        raise InvalidURLError("Only YouTube URLs are supported")

    if parsed.username or parsed.password:
        raise InvalidURLError("Invalid YouTube URL")

    path = parsed.path.strip("/")
    parts = path.split("/")
    query = parse_qs(parsed.query)

    video_id = None

    if host in ("youtu.be", "www.youtu.be"):
        video_id = parts[0]
    elif path == "watch":
        video_id = query.get("v", [None])[0]
    elif len(parts) >= 2 and parts[0] in _VIDEO_PATH_PREFIXES:
        video_id = parts[1]

    if not video_id:
        raise InvalidURLError("Only individual video URLs are supported by search()")

    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise InvalidURLError("Invalid YouTube video ID")

    return video_id
