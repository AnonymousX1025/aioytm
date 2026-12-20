import pytest

from aioytm import PlaylistFilter, YTMusic
from aioytm.constants import ALBUM_FILTER, ARTIST_FILTER, PLAYLIST_FILTERS

try:
    from builders import (
        artist_link,
        explicit_badge,
        list_item,
        make_client,
        play_overlay,
        run,
        search_response,
    )
except ImportError:  # tests/ used as a package
    from .builders import (
        artist_link,
        explicit_badge,
        list_item,
        make_client,
        play_overlay,
        run,
        search_response,
    )

ARTIST = "MUSIC_PAGE_TYPE_ARTIST"
ALBUM = "MUSIC_PAGE_TYPE_ALBUM"


def artist_item(name, browse_id, *meta):
    return list_item(name, browse_id, ARTIST, list(meta))


def playlist_item(title, playlist_id, *meta):
    return list_item(title, "VL" + playlist_id, "MUSIC_PAGE_TYPE_PLAYLIST", list(meta))


# ---------------- artists ----------------


def test_search_artists_parses_audience_and_subscribers():
    response = search_response(
        [
            artist_item("Ariana Grande", "UCone", "Artist", " • ", "100M subscribers"),
            artist_item("Harnoor", "UCtwo", "Artist", " • ", "9.94M monthly audience"),
            artist_item("Ariana Grande", "UCone", "Artist", " • ", "100M subscribers"),  # duplicate
            list_item("Some Album", "MPREb_x", ALBUM, ["Album", " • ", "2020"]),  # not an artist
        ]
    )
    yt, calls = make_client(lambda *_: response)

    artists = run(yt.search_artists("ariana"))

    assert [(a.name, a.id, a.subscribers, a.monthly_audience) for a in artists] == [
        ("Ariana Grande", "UCone", "100M", None),
        ("Harnoor", "UCtwo", None, "9.94M"),
    ]
    assert calls[0]["endpoint"] == "search"
    assert calls[0]["payload"]["params"] == ARTIST_FILTER
    assert artists[0].url == "https://music.youtube.com/channel/UCone"
    assert artists[0].thumbnail.endswith("=s0")


def test_search_artists_respects_limit():
    items = [artist_item(f"Artist {i}", f"UC{i:03d}", "Artist") for i in range(5)]
    yt, _ = make_client(lambda *_: search_response(items))

    assert len(run(yt.search_artists("x", limit=3))) == 3


# ---------------- albums ----------------


def test_search_albums_parses_type_year_artists_and_playlist():
    response = search_response(
        [
            list_item(
                "petal",
                "MPREb_one",
                ALBUM,
                ["Album", " • ", artist_link("Ariana Grande", "UCari"), " • ", "2026"],
                overlay=play_overlay("OLAK5uy_one"),
                **explicit_badge(),
            ),
            list_item(
                "Soundtrack",
                "MPREb_two",
                ALBUM,
                ["Album", " • ", {"text": "Various Artists"}, " • ", "2013"],
            ),
            list_item("Song", "VLPL123", "MUSIC_PAGE_TYPE_PLAYLIST", ["Playlist"]),  # not an album
        ]
    )
    yt, calls = make_client(lambda *_: response)

    albums = run(yt.search_albums("petal"))

    assert calls[0]["payload"]["params"] == ALBUM_FILTER
    assert len(albums) == 2

    first, second = albums
    assert (first.title, first.type, first.year, first.explicit) == ("petal", "Album", "2026", True)
    assert [(a.name, a.id) for a in first.artists] == [("Ariana Grande", "UCari")]
    assert first.playlist_id == "OLAK5uy_one"
    assert first.playlist_url == "https://music.youtube.com/playlist?list=OLAK5uy_one"
    assert first.url == "https://music.youtube.com/browse/MPREb_one"

    assert [(a.name, a.id) for a in second.artists] == [("Various Artists", None)]
    assert second.explicit is False


def test_search_albums_tells_singles_and_eps_apart():
    response = search_response(
        [
            list_item("One", "MPREb_1", ALBUM, ["Single", " • ", "2024"]),
            list_item("Two", "MPREb_2", ALBUM, ["EP", " • ", "2023"]),
        ]
    )
    yt, _ = make_client(lambda *_: response)

    assert [a.type for a in run(yt.search_albums("x"))] == ["Single", "EP"]


# ---------------- playlists ----------------


FEATURED = search_response(
    [
        playlist_item(
            "Sad Anthems", "RDCLAK_one", "Playlist", " • ", "YouTube Music", " • ", "70 songs"
        ),
        playlist_item("Shared", "PLshared", "Playlist", " • ", "YouTube Music"),
    ]
)

COMMUNITY = search_response(
    [
        playlist_item(
            "Shared", "PLshared", "Playlist", " • ", artist_link("Bob", "UCbob"), " • ", "19K views"
        ),
        playlist_item(
            "Mine",
            "PLmine",
            "Playlist",
            " • ",
            artist_link("Bob", "UCbob"),
            " • ",
            "1,200 views",
            " • ",
            "35 songs",
        ),
    ]
)


def playlist_handler(endpoint, payload, params):
    return FEATURED if payload["params"] == PLAYLIST_FILTERS["featured"] else COMMUNITY


def test_search_playlists_defaults_to_featured():
    yt, calls = make_client(playlist_handler)

    playlists = run(yt.search_playlists("sad"))

    assert [call["payload"]["params"] for call in calls] == [PLAYLIST_FILTERS["featured"]]
    assert {p.category for p in playlists} == {"featured"}
    assert playlists[0].title == "Sad Anthems"
    assert playlists[0].id == "RDCLAK_one"
    assert playlists[0].owner == "YouTube Music"
    assert playlists[0].track_count == 70
    assert playlists[0].url == "https://music.youtube.com/playlist?list=RDCLAK_one"


def test_search_playlists_community():
    yt, calls = make_client(playlist_handler)

    playlists = run(yt.search_playlists("sad", playlist_filter=PlaylistFilter.COMMUNITY))

    assert calls[0]["payload"]["params"] == PLAYLIST_FILTERS["community"]
    assert [(p.id, p.owner, p.owner_id, p.views, p.track_count) for p in playlists] == [
        ("PLshared", "Bob", "UCbob", "19K views", None),
        ("PLmine", "Bob", "UCbob", "1,200 views", 35),
    ]
    assert {p.category for p in playlists} == {"community"}


def test_search_playlists_all_puts_featured_first_and_drops_duplicates():
    yt, calls = make_client(playlist_handler)

    playlists = run(yt.search_playlists("sad", playlist_filter=PlaylistFilter.ALL))

    assert [p.id for p in playlists] == ["RDCLAK_one", "PLshared", "PLmine"]
    assert [p.category for p in playlists] == ["featured", "featured", "community"]
    assert len(calls) == 2


def test_search_playlists_all_uses_only_featured_when_it_fills_the_limit():
    # Both categories are searched concurrently; community results are
    # discarded (and its search cancelled) once featured fills the limit.
    yt, calls = make_client(playlist_handler)

    playlists = run(yt.search_playlists("sad", playlist_filter=PlaylistFilter.ALL, limit=2))

    assert [p.id for p in playlists] == ["RDCLAK_one", "PLshared"]
    assert {p.category for p in playlists} == {"featured"}
    assert len(calls) <= 2


def test_search_playlists_rejects_bad_arguments():
    yt, _ = make_client(playlist_handler)

    with pytest.raises(TypeError):
        run(yt.search_playlists("sad", playlist_filter="nonsense"))

    with pytest.raises(TypeError):
        run(yt.search_playlists("sad", playlist_filter="featured"))

    with pytest.raises(ValueError):
        run(yt.search_playlists("   "))

    with pytest.raises(ValueError):
        run(yt.search_playlists("sad", limit=0))


# ---------------- pagination ----------------


def test_searches_follow_continuations_until_the_limit():
    first = search_response(
        [artist_item(f"Artist {i}", f"UC{i:03d}", "Artist") for i in range(2)], continuation="TOKEN"
    )
    second = search_response(
        [artist_item(f"Artist {i}", f"UC{i:03d}", "Artist") for i in range(2, 4)]
    )

    yt = YTMusic(use_visitor=False)
    tokens = []

    async def search_raw(query, songs_only=True, *, params=None):
        return first

    async def get_continuation(token):
        tokens.append(token)
        return second

    yt.search_raw = search_raw
    yt.get_continuation = get_continuation

    artists = run(yt.search_artists("x", limit=3))

    assert [a.id for a in artists] == ["UC000", "UC001", "UC002"]
    assert tokens == ["TOKEN"]
