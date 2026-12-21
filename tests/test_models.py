"""`to_dict()` output and the tree-walking helpers."""

import random
from dataclasses import asdict

from aioytm import Album, Artist, PlaylistDetails, PlaylistTrack
from aioytm.parsers.base import BaseParser


def make_playlist():
    track = PlaylistTrack(
        title="Song",
        id="abcdefghijk",
        artists=[Artist("A", "UCa", "https://music.youtube.com/channel/UCa")],
        album=Album("Al", "MPREx", "https://music.youtube.com/browse/MPREx"),
        thumbnails=[
            {"url": "https://lh3.googleusercontent.com/x=w60-h60", "width": 60, "height": 60}
        ],
        position=1,
    )
    return PlaylistDetails(title="P", id="PLx", owner=Artist("Bob"), tracks=[track, track])


def test_to_dict_matches_the_asdict_layout():
    playlist = make_playlist()

    expected = asdict(playlist)
    expected.pop("thumbnails")
    expected["tracks"] = [track.to_dict() for track in playlist.tracks]
    expected["thumbnail"] = playlist.thumbnail
    expected["url"] = playlist.url

    assert playlist.to_dict() == expected
    assert list(playlist.to_dict()) == list(expected)  # same key order

    track = playlist.tracks[0].to_dict()
    assert "thumbnails" not in track
    assert track["thumbnail"] == "https://lh3.googleusercontent.com/x=s0"
    assert track["artists"] == [
        {"name": "A", "id": "UCa", "url": "https://music.youtube.com/channel/UCa"}
    ]


def test_models_use_slots():
    assert not hasattr(make_playlist(), "__dict__")


def _recursive(data, name):
    if isinstance(data, dict):
        for key, value in data.items():
            if key == name:
                yield value
            else:
                yield from _recursive(value, name)
    elif isinstance(data, list):
        for item in data:
            yield from _recursive(item, name)


def _random_tree(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice([1, "x", None])

    if rng.random() < 0.5:
        return [_random_tree(rng, depth - 1) for _ in range(rng.randint(0, 3))]

    return {
        rng.choice("abcd") + rng.choice(["", "", "1"]): _random_tree(rng, depth - 1)
        for _ in range(rng.randint(0, 4))
    }


def test_tree_walkers_match_a_plain_recursive_walk():
    rng = random.Random(1234)

    for _ in range(2000):
        tree = _random_tree(rng, 7)
        found = BaseParser.find_all(tree, "abc")

        for key in "abc":
            expected = [id(value) for value in _recursive(tree, key)]

            assert [id(value) for value in BaseParser.find_renderers(tree, key)] == expected
            assert [id(value) for value in found[key]] == expected


def test_tree_walkers_accept_scalars():
    assert list(BaseParser.find_renderers(None, "a")) == []
    assert BaseParser.find_all("x", ["a"]) == {"a": []}


def test_song_uses_id_not_video_id():
    track = make_playlist().tracks[0]

    assert track.id == "abcdefghijk"
    assert track.url == "https://music.youtube.com/watch?v=abcdefghijk"
    assert not hasattr(track, "video_id")

    data = track.to_dict()
    assert data["id"] == "abcdefghijk"
    assert "video_id" not in data
