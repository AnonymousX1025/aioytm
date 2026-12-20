"""`get_artist()`, `get_album()` and `get_playlist()`."""

import pytest

from aioytm import InvalidResponseError, InvalidURLError, NetworkError
from aioytm.parsers import DetailsParser

try:
    from builders import (
        artist_link,
        carousel,
        column,
        explicit_badge,
        link,
        make_client,
        run,
        text,
        track_row,
        two_row,
    )
except ImportError:  # tests/ used as a package
    from .builders import (
        artist_link,
        carousel,
        column,
        explicit_badge,
        link,
        make_client,
        run,
        text,
        track_row,
        two_row,
    )

ARTIST_ID = "UCuM1UZGACG0A8yGFUIV2CeA"
ALBUM_ID = "MPREb_QFpeH3GzBe4"

# =====================================================================
# albums
# =====================================================================


def album_page(artists_in_subtitle=True, rows=None, explicit=False):
    subtitle = (
        ["Album", " • "]
        + ([artist_link("Ariana Grande", "UCari"), " • "] if artists_in_subtitle else [])
        + ["2026"]
    )

    header = {
        "title": text("petal"),
        "subtitle": {
            "runs": [{"text": part} if isinstance(part, str) else part for part in subtitle]
        },
        "secondSubtitle": text("3 songs", " • ", "11 minutes"),
        "straplineTextOne": text("Various Artists"),
        "description": {"musicDescriptionShelfRenderer": {"description": text("About the album")}},
        "thumbnail": {
            "musicThumbnailRenderer": {
                "thumbnail": {"thumbnails": [{"url": "https://a/b", "width": 226, "height": 226}]}
            }
        },
        "buttons": [
            {
                "musicPlayButtonRenderer": {
                    "playNavigationEndpoint": {
                        "watchPlaylistEndpoint": {"playlistId": "OLAK5uy_album"}
                    }
                }
            }
        ],
    }

    if explicit:
        header.update(explicit_badge())

    rows = rows if rows is not None else [track_row(1), track_row(2), track_row(3, duration="4:00")]

    return {
        "contents": {
            "header": {"musicResponsiveHeaderRenderer": header},
            "tracks": {"musicShelfRenderer": {"contents": rows}},
            "more": carousel(
                "Other versions",
                [
                    two_row(
                        "petal (Deluxe)",
                        "MPREb_deluxe",
                        [{"text": "Album"}, {"text": " • "}, {"text": "2026"}],
                    )
                ],
            ),
        }
    }


def test_get_album_parses_header_and_tracks():
    yt, calls = make_client(lambda *_: album_page())

    album = run(yt.get_album(ALBUM_ID))

    assert calls[0]["endpoint"] == "browse"
    assert calls[0]["payload"] == {"browseId": ALBUM_ID}

    assert (album.title, album.id, album.type, album.year) == ("petal", ALBUM_ID, "Album", "2026")
    assert [(a.name, a.id) for a in album.artists] == [("Ariana Grande", "UCari")]
    assert album.description == "About the album"
    assert album.playlist_id == "OLAK5uy_album"
    assert album.track_count == 3
    assert album.duration == "11 minutes"
    assert album.duration_seconds == 210 + 210 + 240
    assert album.url == f"https://music.youtube.com/browse/{ALBUM_ID}"
    assert album.thumbnail == "https://a/b"

    assert [t.track_number for t in album.tracks] == [1, 2, 3]
    assert album.tracks[0].title == "Song 1"
    assert album.tracks[0].duration == "3:30"
    assert album.tracks[0].album.name == "petal"
    assert album.tracks[0].available is True

    assert [(v.title, v.id) for v in album.other_versions] == [("petal (Deluxe)", "MPREb_deluxe")]


def test_get_album_uses_the_strapline_for_various_artists():
    yt, _ = make_client(lambda *_: album_page(artists_in_subtitle=False))

    album = run(yt.get_album(ALBUM_ID))

    assert [(a.name, a.id) for a in album.artists] == [("Various Artists", None)]
    # Tracks with no linked artist inherit the album's.
    rows = [track_row(1, artists=(("Unlinked", None),))]
    yt, _ = make_client(lambda *_: album_page(artists_in_subtitle=False, rows=rows))
    assert [a.name for a in run(yt.get_album(ALBUM_ID)).tracks[0].artists] == ["Various Artists"]


def test_get_album_flags_explicit_albums():
    yt, _ = make_client(lambda *_: album_page(explicit=True))

    assert run(yt.get_album(ALBUM_ID)).explicit is True


def test_get_album_skips_tracks_without_a_video():
    rows = [track_row(1), track_row(2, video_id=False), track_row(3)]
    yt, _ = make_client(lambda *_: album_page(rows=rows))

    album = run(yt.get_album(ALBUM_ID))

    assert len(album.tracks) == 2
    assert album.track_count == 3  # as reported by the page


def test_get_album_accepts_urls_and_rejects_everything_else():
    yt, calls = make_client(lambda *_: album_page())

    run(yt.get_album(f"https://music.youtube.com/browse/{ALBUM_ID}"))
    assert calls[0]["payload"]["browseId"] == ALBUM_ID

    for bad in (
        "",
        "not an id",
        "UCuM1UZGACG0A8yGFUIV2CeA",
        f"https://example.com/browse/{ALBUM_ID}",
    ):
        with pytest.raises(InvalidURLError):
            run(yt.get_album(bad))


def test_get_album_raises_on_an_unrecognised_response():
    yt, _ = make_client(lambda *_: {"contents": {}})

    with pytest.raises(InvalidResponseError):
        run(yt.get_album(ALBUM_ID))


def test_album_to_dict_is_serialisable():
    import json

    yt, _ = make_client(lambda *_: album_page())

    data = run(yt.get_album(ALBUM_ID)).to_dict()

    assert json.loads(json.dumps(data))["tracks"][0]["track_number"] == 1
    assert "thumbnails" not in data


# =====================================================================
# artists
# =====================================================================


def song_row(index, album=True):
    row = track_row(index, title="Top", artists=(("Harnoor", ARTIST_ID),))
    renderer = row["musicResponsiveListItemRenderer"]
    renderer["flexColumns"] += [column(f"{index}M plays")]

    if album:
        renderer["flexColumns"] += [
            column(link("Waalian", "MPREb_waalian", "MUSIC_PAGE_TYPE_ALBUM"))
        ]

    return row


def artist_page():
    header = {
        "title": text("Harnoor"),
        "description": text("About Harnoor"),
        "subscriptionButton": {"subscribeButtonRenderer": {"subscriberCountText": text("132K")}},
        "monthlyListenerCount": text("9.94M monthly audience"),
        "thumbnail": {
            "musicThumbnailRenderer": {
                "thumbnail": {"thumbnails": [{"url": "https://a/b", "width": 1, "height": 1}]}
            }
        },
    }

    songs = {
        "musicShelfRenderer": {
            "title": {
                "runs": [
                    {
                        "text": "Songs",
                        "navigationEndpoint": {
                            "browseEndpoint": {
                                "browseId": "VLOLAK5uy_songs",
                                "params": "ggMCCAI%3D",
                            }
                        },
                    }
                ]
            },
            "contents": [song_row(1), song_row(2)],
        }
    }

    return {
        "header": {"musicImmersiveHeaderRenderer": header},
        "contents": {
            "songs": songs,
            "albums": carousel(
                "Albums",
                [two_row("8 Chances", "MPREb_8", [{"text": "2021"}], playlist_id="OLAK5uy_8")],
            ),
            "singles": carousel(
                "Singles & EPs",
                [
                    two_row(
                        "Paper Hearts",
                        "MPREb_ph",
                        [{"text": "Single"}, {"text": " • "}, {"text": "2026"}],
                    )
                ],
                more=("MPADUCartist", "singles-params"),
            ),
            "playlists": carousel(
                "Playlists by Harnoor",
                [
                    two_row(
                        "This is Harnoor",
                        "VLPLthis",
                        [
                            {"text": "Playlist"},
                            {"text": " • "},
                            {"text": "Harhnoor"},
                            {"text": " • "},
                            {"text": "6.4K views"},
                        ],
                    )
                ],
                more=("UCartist", "playlist-params"),
            ),
            "related": carousel(
                "Fans might also like",
                [two_row("Harman Hundal", "UCharman", [{"text": "158K monthly audience"}])],
            ),
            "ignored": carousel("Videos", [two_row("A video", "MPREb_video", [{"text": "x"}])]),
        },
    }


def full_sections(endpoint, payload, params):
    """Serve the artist page, plus the longer "show all" sections."""

    browse_id = payload.get("browseId", "")

    if payload.get("params") == "singles-params":
        return {
            "x": [
                two_row(
                    "Paper Hearts",
                    "MPREb_ph",
                    [{"text": "Single"}, {"text": " • "}, {"text": "2026"}],
                ),
                two_row(
                    "Older EP", "MPREb_ep", [{"text": "EP"}, {"text": " • "}, {"text": "2019"}]
                ),
            ]
        }

    if payload.get("params") == "playlist-params":
        return {
            "x": [
                two_row("This is Harnoor", "VLPLthis", [{"text": "Playlist"}]),
                two_row(
                    "More", "VLPLmore", [{"text": "Playlist"}, {"text": " • "}, {"text": "Someone"}]
                ),
            ]
        }

    assert browse_id == ARTIST_ID
    return artist_page()


def test_get_artist_parses_the_page_without_expansion():
    yt, calls = make_client(full_sections)

    artist = run(yt.get_artist(ARTIST_ID, expand=False))

    assert len(calls) == 1
    assert (artist.name, artist.id, artist.description) == ("Harnoor", ARTIST_ID, "About Harnoor")
    assert (artist.subscribers, artist.monthly_audience) == ("132K", "9.94M")
    assert artist.songs_playlist_id == "OLAK5uy_songs"
    assert artist.songs_browse_id == "VLOLAK5uy_songs"
    assert artist.songs_browse_params == "ggMCCAI%3D"
    assert artist.url == f"https://music.youtube.com/channel/{ARTIST_ID}"

    assert [s.title for s in artist.top_songs] == ["Top 1", "Top 2"]
    assert artist.top_songs[0].album.name == "Waalian"
    assert artist.top_songs[0].artists[0].id == ARTIST_ID

    assert [(a.title, a.type, a.year, a.playlist_id) for a in artist.albums] == [
        ("8 Chances", "Album", "2021", "OLAK5uy_8")
    ]
    assert [(a.title, a.type, a.year) for a in artist.singles] == [
        ("Paper Hearts", "Single", "2026")
    ]
    assert [(p.title, p.id, p.owner, p.views) for p in artist.playlists] == [
        ("This is Harnoor", "PLthis", "Harhnoor", "6.4K views")
    ]
    assert [(r.name, r.id, r.monthly_audience) for r in artist.related_artists] == [
        ("Harman Hundal", "UCharman", "158K")
    ]


def test_get_artist_expands_sections_by_default():
    yt, calls = make_client(full_sections)

    artist = run(yt.get_artist(f"https://music.youtube.com/channel/{ARTIST_ID}"))

    assert len(calls) == 3  # page + singles + playlists (albums has no "show all")
    assert [(a.title, a.type) for a in artist.singles] == [
        ("Paper Hearts", "Single"),
        ("Older EP", "EP"),
    ]
    assert [p.id for p in artist.playlists] == ["PLthis", "PLmore"]
    assert len(artist.albums) == 1

    playlist_call = next(c for c in calls if c["payload"].get("params") == "playlist-params")
    assert playlist_call["context_extra"]["clickTracking"] == {"clickTrackingParams": "CT"}


def test_a_failed_expansion_keeps_the_shorter_section():
    def handler(endpoint, payload, params):
        if payload.get("params") == "singles-params":
            raise NetworkError("boom")

        return full_sections(endpoint, payload, params)

    yt, _ = make_client(handler)

    artist = run(yt.get_artist(ARTIST_ID))

    assert [a.title for a in artist.singles] == ["Paper Hearts"]
    assert [p.id for p in artist.playlists] == ["PLthis", "PLmore"]


def test_get_artist_requests_the_page_in_english():
    # Sections are recognised by their English titles, so a client with
    # another language must still fetch the artist page in English.
    yt, calls = make_client(full_sections)
    yt.language = "ja"

    run(yt.get_artist(ARTIST_ID, expand=False))

    assert calls[0]["context_extra"] == {"client": {"hl": "en"}}


def test_get_artist_rejects_bad_input_and_unknown_pages():
    yt, _ = make_client(lambda *_: {"contents": {}})

    with pytest.raises(InvalidURLError):
        run(yt.get_artist("nope"))

    with pytest.raises(InvalidResponseError):
        run(yt.get_artist(ARTIST_ID))


def test_artist_to_dict_is_serialisable():
    import json

    yt, _ = make_client(full_sections)

    data = run(yt.get_artist(ARTIST_ID)).to_dict()

    assert json.loads(json.dumps(data))["singles"][1]["type"] == "EP"


def test_section_titles_are_classified():
    classify = DetailsParser.classify_section

    assert classify("Albums") == "albums"
    assert classify("Singles & EPs") == "singles"
    assert classify("Playlists by Someone") == "playlists"
    assert classify("Fans might also like") == "related_artists"
    assert classify("Videos") is None


# =====================================================================
# playlists
# =====================================================================


def playlist_header(owner="linked"):
    header = {
        "title": text("My List"),
        "subtitle": text("Playlist", " • ", "2025"),
        "secondSubtitle": text("5,000 views", " • ", "4 songs", " • ", "15 minutes"),
        "thumbnail": {
            "musicThumbnailRenderer": {
                "thumbnail": {"thumbnails": [{"url": "https://a/b", "width": 1, "height": 1}]}
            }
        },
    }

    if owner == "linked":
        header["straplineTextOne"] = {"runs": [artist_link("Bob", "UCbob")]}
    elif owner == "plain":
        header["straplineTextOne"] = text("Plain Owner")

    return {"musicResponsiveHeaderRenderer": header}


def continuation_item(token, kind="command"):
    return {
        "continuationItemRenderer": {
            "continuationEndpoint": {
                "clickTrackingParams": "CT",
                "continuationCommand": {"token": token},
            }
        }
    }


def playlist_page(rows, token=None, owner="linked"):
    contents = list(rows) + ([continuation_item(token)] if token else [])
    return {
        "header": playlist_header(owner),
        "contents": {"musicPlaylistShelfRenderer": {"contents": contents}},
    }


def appended(rows, token=None):
    items = list(rows) + ([continuation_item(token)] if token else [])
    return {
        "onResponseReceivedActions": [
            {"appendContinuationItemsAction": {"continuationItems": items}}
        ]
    }


def paged_handler(endpoint, payload, params):
    if payload.get("continuation") == "T2":
        return appended([track_row(3), track_row(4)])

    return playlist_page([track_row(1, set_id="S1"), track_row(2, video_id=False)], token="T2")


def test_get_playlist_parses_header_and_follows_continuations():
    yt, calls = make_client(paged_handler)

    playlist = run(yt.get_playlist("PLabc123"))

    assert calls[0]["payload"] == {"browseId": "VLPLabc123"}
    assert calls[1]["payload"] == {"continuation": "T2"}
    assert calls[1]["context_extra"] == {"clickTracking": {"clickTrackingParams": "CT"}}

    assert (playlist.title, playlist.id, playlist.year) == ("My List", "PLabc123", "2025")
    assert (playlist.owner.name, playlist.owner.id) == ("Bob", "UCbob")
    assert (playlist.views, playlist.track_count, playlist.duration) == (
        "5,000 views",
        4,
        "15 minutes",
    )
    assert playlist.url == "https://music.youtube.com/playlist?list=PLabc123"

    # The unplayable row 2 is counted, not returned, and still uses up a position.
    assert [t.position for t in playlist.tracks] == [1, 3, 4]
    assert playlist.unavailable_count == 1
    assert playlist.tracks[0].playlist_set_video_id == "S1"
    assert playlist.complete is True
    assert playlist.duration_seconds == 3 * 210


def test_get_playlist_limit_and_fetch_all():
    yt, calls = make_client(paged_handler)

    limited = run(yt.get_playlist("PLabc123", limit=1))
    assert len(limited.tracks) == 1
    assert limited.complete is False
    assert len(calls) == 1

    first_page = run(yt.get_playlist("PLabc123", fetch_all=False))
    assert len(first_page.tracks) == 1
    assert first_page.complete is False
    assert first_page.duration_seconds is None


def test_get_playlist_respects_max_pages():
    def endless(endpoint, payload, params):
        token = payload.get("continuation")
        number = int(token[1:]) + 1 if token else 1
        return (
            appended([track_row(number)], token=f"T{number}")
            if token
            else playlist_page([track_row(0)], token="T1")
        )

    yt, calls = make_client(endless)

    playlist = run(yt.get_playlist("PLabc123", max_pages=3))

    assert len(calls) == 3
    assert playlist.complete is False


def test_a_failed_continuation_returns_what_was_fetched():
    def handler(endpoint, payload, params):
        if payload.get("continuation"):
            raise NetworkError("boom")

        return playlist_page([track_row(1)], token="T2")

    yt, _ = make_client(handler)

    playlist = run(yt.get_playlist("PLabc123"))

    assert len(playlist.tracks) == 1
    assert playlist.complete is False


def test_legacy_continuations_send_the_token_as_url_params():
    def handler(endpoint, payload, params):
        if params.get("continuation"):
            return {
                "continuationContents": {
                    "musicPlaylistShelfContinuation": {"contents": [track_row(2)]}
                }
            }

        return {
            "header": playlist_header(),
            "contents": {
                "musicPlaylistShelfRenderer": {
                    "contents": [track_row(1)],
                    "continuations": [
                        {
                            "nextContinuationData": {
                                "continuation": "LEGACY",
                                "clickTrackingParams": "CT",
                            }
                        }
                    ],
                }
            },
        }

    yt, calls = make_client(handler)

    playlist = run(yt.get_playlist("PLabc123"))

    assert len(playlist.tracks) == 2
    assert calls[1]["params"] == {"continuation": "LEGACY", "ctoken": "LEGACY", "type": "next"}


def test_completeness_requires_the_reported_count_to_match():
    # Header says 4 songs but the playlist only lists 2.
    yt, _ = make_client(lambda *_: playlist_page([track_row(1), track_row(2)]))

    playlist = run(yt.get_playlist("PLabc123"))

    assert len(playlist.tracks) == 2
    assert playlist.complete is False


def test_owner_falls_back_when_the_header_has_no_channel_link():
    yt, _ = make_client(
        lambda *_: playlist_page([track_row(i) for i in range(1, 5)], owner="plain")
    )
    assert run(yt.get_playlist("PLabc123")).owner.name == "Plain Owner"

    yt, _ = make_client(lambda *_: playlist_page([track_row(i) for i in range(1, 5)], owner=None))
    assert run(yt.get_playlist("PLabc123")).owner is None


def test_get_playlist_accepts_ids_and_urls_and_rejects_the_rest():
    yt, calls = make_client(lambda *_: playlist_page([track_row(i) for i in range(1, 5)]))

    for value in (
        "PLabc123",
        "VLPLabc123",
        "https://music.youtube.com/playlist?list=PLabc123",
        "https://www.youtube.com/playlist?list=PLabc123&si=x",
    ):
        run(yt.get_playlist(value, fetch_all=False))
        assert calls[-1]["payload"]["browseId"] == "VLPLabc123"

    for bad in (
        "",
        "has space",
        "https://example.com/playlist?list=PL1",
        "https://music.youtube.com/playlist",
    ):
        with pytest.raises(InvalidURLError):
            run(yt.get_playlist(bad))

    for bad_limit in (-1, 0, True, 2.5):
        with pytest.raises(ValueError):
            run(yt.get_playlist("PLabc123", limit=bad_limit))

    with pytest.raises(ValueError):
        run(yt.get_playlist("PLabc123", max_pages=0))


def test_playlist_to_dict_is_serialisable():
    import json

    yt, _ = make_client(paged_handler)

    data = run(yt.get_playlist("PLabc123")).to_dict()

    assert json.loads(json.dumps(data))["tracks"][1]["position"] == 3
