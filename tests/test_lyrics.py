"""Pronunciation and translation support in `get_lyrics()` and `Lyrics`."""

import asyncio

import pytest

from aioytm import LyricLine, Lyrics, LyricsFilter, LyricsMode, NetworkError, YTMusic
from aioytm.parsers import LyricsParser


def run(coro):
    return asyncio.run(coro)


def make_lyrics():
    return Lyrics(
        synced=True,
        source="LyricFind",
        text="♪\nline one\nline two",
        lines=[
            LyricLine(text="♪", start_ms=0, end_ms=1000),
            LyricLine(text="line one", start_ms=1000, end_ms=2000),
            LyricLine(text="line two", start_ms=2000, end_ms=3500),
        ],
        video_id="abcdefghijk",
        lyrics_id="MPLYt_x",
    )


def timed_response(tokens=None):
    data = {
        "sourceMessage": "Source: LyricFind",
        "timedLyricsData": [
            {
                "lyricLine": text,
                "cueRange": {
                    "startTimeMilliseconds": str(start),
                    "endTimeMilliseconds": str(end),
                },
            }
            for text, start, end in (
                ("♪", 0, 1000),
                ("line one", 1000, 2000),
                ("line two", 2000, 3500),
            )
        ],
        **(tokens or {}),
    }

    return {
        "contents": {
            "elementRenderer": {
                "newElement": {
                    "type": {"componentType": {"model": {"timedLyricsModel": {"lyricsData": data}}}}
                }
            }
        }
    }


def continuation_response(*texts):
    return {
        "continuationContents": {
            "musicLyricsContinuation": {
                "lyricsTranslations": [{"translatedLyricText": text} for text in texts]
            }
        }
    }


def make_client(tokens, continuations):
    """A client whose lyrics requests are answered from memory."""

    yt = YTMusic(use_visitor=False)
    requested = []

    async def next_raw(video_id):
        return {"browseEndpoint": {"browseId": "MPLYt_x"}}

    async def browse_raw(lyrics_id, *, timed):
        return timed_response(tokens)

    async def continuation_raw(token):
        requested.append(token)
        result = continuations[token]

        if isinstance(result, Exception):
            raise result

        return result

    yt.lyrics_next_raw = next_raw
    yt.lyrics_browse_raw = browse_raw
    yt.lyrics_continuation_raw = continuation_raw

    return yt, requested


# ---------------- model ----------------


def test_has_flags_follow_the_lines():
    lyrics = make_lyrics()

    assert not lyrics.has_pronunciation
    assert not lyrics.has_translation

    lyrics.lines[1].translation = "hello"

    assert lyrics.has_translation
    assert not lyrics.has_pronunciation


def test_to_lrc_modes_fall_back_to_original_for_instrumental_lines():
    lyrics = make_lyrics()
    lyrics.lines[1].pronunciation = "lain wun"
    lyrics.lines[2].pronunciation = "lain too"

    assert lyrics.to_lrc().splitlines()[1] == "[00:01.00]line one"
    assert lyrics.to_lrc(mode=LyricsMode.PRONUNCIATION).splitlines() == [
        "[00:00.00]♪",
        "[00:01.00]lain wun",
        "[00:02.00]lain too",
    ]


def test_to_lrc_and_to_srt_reject_missing_or_invalid_modes():
    lyrics = make_lyrics()

    with pytest.raises(ValueError):
        lyrics.to_lrc(mode=LyricsMode.TRANSLATION)

    with pytest.raises(ValueError):
        lyrics.to_srt(mode=LyricsMode.PRONUNCIATION)

    with pytest.raises(TypeError):
        lyrics.to_lrc(mode="nonsense")

    # Plain strings are rejected even when they name a valid mode.
    with pytest.raises(TypeError):
        lyrics.to_lrc(mode="original")


def test_to_srt_uses_the_requested_mode():
    lyrics = make_lyrics()
    lyrics.lines[1].translation = "first"
    lyrics.lines[2].translation = "second"

    assert "00:00:01,000 --> 00:00:02,000\nfirst" in lyrics.to_srt(mode=LyricsMode.TRANSLATION)


def test_to_dict_keeps_the_old_shape_without_extras():
    data = make_lyrics().to_dict()

    assert "translation_source" not in data
    assert data["lines"][0] == {"text": "♪", "start_ms": 0, "end_ms": 1000}


def test_to_dict_includes_extras_when_present():
    lyrics = make_lyrics()
    lyrics.translation_source = "Translated by Google"
    lyrics.lines[1].translation = "first"
    lyrics.lines[1].pronunciation = "lain wun"

    data = lyrics.to_dict()

    assert data["translation_source"] == "Translated by Google"
    assert data["lines"][1]["translation"] == "first"
    assert data["lines"][1]["pronunciation"] == "lain wun"
    assert "translation" not in data["lines"][2]


# ---------------- parser ----------------


def test_extract_extended_tokens():
    parser = LyricsParser()

    tokens = parser.extract_extended_tokens(
        timed_response(
            {
                "pronunciationContinuationToken": "P",
                "translationContinuationToken": "T",
                "translationSourceMessage": "Translated by Google",
            }
        )
    )

    assert tokens == {
        "pronunciation": "P",
        "translation": "T",
        "translation_source": "Translated by Google",
    }


def test_extract_extended_tokens_when_unavailable():
    assert LyricsParser().extract_extended_tokens(timed_response()) == {}
    assert LyricsParser().extract_extended_tokens({}) == {}


def test_parse_extended_lyrics():
    parser = LyricsParser()

    assert parser.parse_extended_lyrics(continuation_response("a", "b")) == ["a", "b"]
    assert parser.parse_extended_lyrics({}) is None


def test_merge_skips_instrumental_lines():
    lyrics = make_lyrics()

    LyricsParser().merge_extended_lyrics(lyrics, translation=["first", "second"])

    assert [line.translation for line in lyrics.lines] == [None, "first", "second"]


def test_merge_ignores_a_list_that_does_not_line_up():
    lyrics = make_lyrics()

    LyricsParser().merge_extended_lyrics(lyrics, translation=["only one"])

    assert not lyrics.has_translation


# ---------------- client ----------------


def test_get_lyrics_attaches_pronunciation_and_translation():
    yt, requested = make_client(
        {
            "pronunciationContinuationToken": "P",
            "translationContinuationToken": "T",
            "translationSourceMessage": "Translated by Google",
        },
        {
            "P": continuation_response("lain wun", "lain too"),
            "T": continuation_response("first", "second"),
        },
    )

    lyrics = run(
        yt.get_lyrics(
            "abcdefghijk", lyrics_filter=[LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION]
        )
    )

    assert sorted(requested) == ["P", "T"]
    assert lyrics.translation_source == "Translated by Google"
    assert [line.pronunciation for line in lyrics.lines] == [None, "lain wun", "lain too"]
    assert [line.translation for line in lyrics.lines] == [None, "first", "second"]


def test_get_lyrics_makes_no_extra_requests_by_default():
    yt, requested = make_client(
        {"translationContinuationToken": "T"}, {"T": continuation_response("a", "b")}
    )

    lyrics = run(yt.get_lyrics("abcdefghijk"))

    assert requested == []
    assert not lyrics.has_translation


def test_get_lyrics_only_requests_what_was_asked_for():
    yt, requested = make_client(
        {"pronunciationContinuationToken": "P", "translationContinuationToken": "T"},
        {"P": continuation_response("a", "b"), "T": continuation_response("c", "d")},
    )

    lyrics = run(yt.get_lyrics("abcdefghijk", lyrics_filter=LyricsFilter.TRANSLATION))

    assert requested == ["T"]
    assert lyrics.has_translation
    assert not lyrics.has_pronunciation


def test_a_failed_extra_request_keeps_the_lyrics_and_the_other_extra():
    yt, _ = make_client(
        {"pronunciationContinuationToken": "P", "translationContinuationToken": "T"},
        {"P": NetworkError("boom"), "T": continuation_response("first", "second")},
    )

    lyrics = run(
        yt.get_lyrics(
            "abcdefghijk", lyrics_filter=[LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION]
        )
    )

    assert len(lyrics.lines) == 3
    assert not lyrics.has_pronunciation
    assert lyrics.has_translation


def test_tracks_without_extras_are_left_untouched():
    yt, requested = make_client({}, {})

    lyrics = run(
        yt.get_lyrics(
            "abcdefghijk", lyrics_filter=[LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION]
        )
    )

    assert requested == []
    assert lyrics.translation_source is None
    assert not lyrics.has_pronunciation


def test_get_lyrics_rejects_plain_string_filters():
    yt, requested = make_client({"translationContinuationToken": "T"}, {})

    for bad in ("translation", ["translation"], [LyricsFilter.TRANSLATION, "pronunciation"], 5):
        with pytest.raises(TypeError):
            run(yt.get_lyrics("abcdefghijk", lyrics_filter=bad))

    assert requested == []
