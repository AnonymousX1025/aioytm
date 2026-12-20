import pytest

from aioytm import InvalidURLError
from aioytm.utils.urls import extract_video_id

VIDEO_ID = "dQw4w9WgXcQ"


@pytest.mark.parametrize(
    "value",
    [
        VIDEO_ID,
        f"https://music.youtube.com/watch?v={VIDEO_ID}",
        f"https://music.youtube.com/watch?v={VIDEO_ID}&list=RDxyz",
        f"https://www.youtube.com/watch?v={VIDEO_ID}",
        f"youtube.com/watch?v={VIDEO_ID}",  # scheme omitted
        f"https://youtu.be/{VIDEO_ID}",
        f"youtu.be/{VIDEO_ID}",  # scheme omitted
        f"https://www.youtube.com/shorts/{VIDEO_ID}",
        f"https://www.youtube.com/live/{VIDEO_ID}",
        f"https://www.youtube.com/embed/{VIDEO_ID}",
        f"https://m.youtube.com/v/{VIDEO_ID}",
        f"  {VIDEO_ID}  ",  # surrounding whitespace
    ],
)
def test_recognizes_valid_video_ids_and_urls(value):
    assert extract_video_id(value) == VIDEO_ID


@pytest.mark.parametrize(
    "value",
    [
        "deja vu olivia rodrigo",  # a plain search query
        "not a url at all",
        "",
        "youtube",  # too short / not a host match
    ],
)
def test_returns_none_for_non_youtube_values(value):
    assert extract_video_id(value) is None


def test_rejects_non_youtube_host():
    with pytest.raises(InvalidURLError):
        extract_video_id("https://vimeo.com/123456789")


def test_rejects_youtube_host_with_no_video_id():
    with pytest.raises(InvalidURLError):
        extract_video_id("https://music.youtube.com/playlist?list=PL123")


def test_rejects_credentials_in_url():
    with pytest.raises(InvalidURLError):
        extract_video_id(f"https://user:pass@youtube.com/watch?v={VIDEO_ID}")


def test_rejects_malformed_video_id_in_url():
    with pytest.raises(InvalidURLError):
        extract_video_id("https://youtu.be/too-short")
