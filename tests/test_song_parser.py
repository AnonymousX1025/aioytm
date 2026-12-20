import pytest

from aioytm import Album, Artist
from aioytm.exceptions import InvalidResponseError
from aioytm.parsers import SongParser


def _flex_column(text, navigation_endpoint=None):
    run = {"text": text}
    if navigation_endpoint is not None:
        run["navigationEndpoint"] = navigation_endpoint
    return {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [run]}}}


def _artist_endpoint(browse_id):
    return {
        "browseEndpoint": {
            "browseId": browse_id,
            "browseEndpointContextSupportedConfigs": {
                "browseEndpointContextMusicConfig": {"pageType": "MUSIC_PAGE_TYPE_ARTIST"}
            },
        }
    }


def _album_endpoint(browse_id):
    return {
        "browseEndpoint": {
            "browseId": browse_id,
            "browseEndpointContextSupportedConfigs": {
                "browseEndpointContextMusicConfig": {"pageType": "MUSIC_PAGE_TYPE_ALBUM"}
            },
        }
    }


def make_song_renderer(
    title="Test Song",
    video_id="abcdefghijk",
    artist_name="Test Artist",
    artist_id="UC12345",
    album_name="Test Album",
    album_id="MPREb_abc123",
    duration="3:45",
    explicit=False,
):
    metadata_runs = [
        {
            "musicResponsiveListItemFlexColumnRenderer": {
                "text": {
                    "runs": [
                        {"text": artist_name, "navigationEndpoint": _artist_endpoint(artist_id)},
                        {"text": " • "},
                        {"text": album_name, "navigationEndpoint": _album_endpoint(album_id)},
                        {"text": " • "},
                        {"text": duration},
                    ]
                }
            }
        },
    ]

    renderer = {
        "flexColumns": [_flex_column(title), *metadata_runs],
        "playlistItemData": {"videoId": video_id},
        "thumbnail": {
            "musicThumbnailRenderer": {
                "thumbnail": {
                    "thumbnails": [
                        {"url": "https://example.com/small.jpg", "width": 60, "height": 60},
                        {"url": "https://example.com/large.jpg", "width": 400, "height": 400},
                    ]
                }
            }
        },
    }

    if explicit:
        renderer["badges"] = [
            {"musicInlineBadgeRenderer": {"icon": {"iconType": "MUSIC_EXPLICIT_BADGE"}}}
        ]

    return renderer


def wrap_in_search_response(*renderers):
    return {
        "contents": {
            "tabbedSearchResultsRenderer": {
                "tabs": [
                    {
                        "tabRenderer": {
                            "content": {
                                "sectionListRenderer": {
                                    "contents": [
                                        {
                                            "musicShelfRenderer": {
                                                "contents": [
                                                    {"musicResponsiveListItemRenderer": r}
                                                    for r in renderers
                                                ]
                                            }
                                        }
                                    ]
                                }
                            }
                        }
                    }
                ]
            }
        }
    }


@pytest.fixture
def parser():
    return SongParser()


def test_parse_song_extracts_title_artist_album_duration(parser):
    song = parser.parse_song(make_song_renderer())

    assert song.title == "Test Song"
    assert song.video_id == "abcdefghijk"

    assert isinstance(song.artists[0], Artist)
    assert song.artists[0].name == "Test Artist"
    assert song.artists[0].url == "https://music.youtube.com/channel/UC12345"

    assert isinstance(song.album, Album)
    assert song.album.name == "Test Album"
    assert song.album.url == "https://music.youtube.com/browse/MPREb_abc123"

    assert song.duration == "3:45"
    assert song.duration_seconds == 225


def test_parse_song_picks_largest_thumbnail(parser):
    song = parser.parse_song(make_song_renderer())
    assert song.thumbnail == "https://example.com/large.jpg"


def test_parse_song_detects_explicit_badge(parser):
    clean = parser.parse_song(make_song_renderer(explicit=False))
    explicit = parser.parse_song(make_song_renderer(explicit=True))

    assert clean.explicit is False
    assert explicit.explicit is True


def test_parse_song_returns_none_when_title_or_video_id_missing():
    renderer = make_song_renderer()
    del renderer["playlistItemData"]

    assert SongParser().parse_song(renderer) is None


def test_parse_songs_deduplicates_by_video_id(parser):
    response = wrap_in_search_response(
        make_song_renderer(video_id="same_id_123"),
        make_song_renderer(video_id="same_id_123"),
        make_song_renderer(video_id="other_id_456"),
    )

    songs = parser.parse_songs(response)

    assert len(songs) == 2
    assert {s.video_id for s in songs} == {"same_id_123", "other_id_456"}


def test_parse_player_builds_song_from_video_details(parser):
    response = {
        "videoDetails": {
            "title": "Player Song",
            "videoId": "zzzzzzzzzzz",
            "author": "Player Artist",
            "channelId": "UC999",
            "lengthSeconds": "185",
            "viewCount": "2500000",
            "musicVideoType": "MUSIC_VIDEO_TYPE_ATV",
            "thumbnail": {
                "thumbnails": [{"url": "https://example.com/p.jpg", "width": 120, "height": 120}]
            },
        }
    }

    song = parser.parse_player(response)

    assert song.title == "Player Song"
    assert song.video_id == "zzzzzzzzzzz"
    assert song.artists[0].name == "Player Artist"
    assert song.duration == "3:05"
    assert song.duration_seconds == 185
    assert song.views == "2.5M views"


def test_parse_player_raises_on_missing_details(parser):
    response = {"playabilityStatus": {"status": "ERROR", "reason": "Video unavailable"}}

    with pytest.raises(InvalidResponseError):
        parser.parse_player(response)


def test_song_to_dict_is_json_friendly(parser):
    song = parser.parse_song(make_song_renderer())
    data = song.to_dict()

    # Nested dataclasses serialize to plain dicts.
    assert data["artists"][0] == {
        "name": "Test Artist",
        "id": "UC12345",
        "url": "https://music.youtube.com/channel/UC12345",
    }
    assert data["album"]["name"] == "Test Album"
    assert data["url"] == "https://music.youtube.com/watch?v=abcdefghijk"
    assert "thumbnails" not in data  # internal field, replaced by "thumbnail"
