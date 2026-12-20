# Lyrics

[`get_lyrics()`](../reference/client.md#get_lyrics) takes a video ID or a
YouTube URL and returns a [`Lyrics`](../reference/models.md#lyrics) object,
or `None` when the track has no lyrics.

```python
lyrics = await yt.get_lyrics("https://music.youtube.com/watch?v=ORrFJ63nlcA")

if lyrics:
    print(lyrics.source)  # e.g. "LyricFind"
    print(lyrics.text)
```

## Synced and plain lyrics

YouTube Music has two kinds of lyrics:

- **Synced** — each line has a start and end time. Only YouTube Music's
  Android app receives these, so aioytm makes this one request as the
  Android client.
- **Plain** — the whole text with no timing.

By default `get_lyrics()` asks for synced lyrics and, if the track doesn't
have them, falls back to plain lyrics. Check `synced` to see which you got:

```python
lyrics = await yt.get_lyrics(video_id)

if lyrics and lyrics.synced:
    for line in lyrics.lines:
        print(f"[{line.start_ms:>7} ms → {line.end_ms:>7} ms] {line.text}")
```

| Call | Result |
| ---- | ------ |
| `get_lyrics(v)` | Synced if available, otherwise plain, otherwise `None`. |
| `get_lyrics(v, fallback=False)` | Synced lyrics or `None` — never plain. |
| `get_lyrics(v, synced=False)` | Plain lyrics or `None`, with no Android-client request. |

In plain lyrics, `lines` holds one `LyricLine` per line of text with
`start_ms` and `end_ms` set to `None`.

## Pronunciation and translation

For some tracks — often non-English songs — YouTube Music also offers a
**pronunciation** (romanisation, e.g. romaji for Japanese) and an English
**translation**. Request them with `lyrics_filter`:

```python
from aioytm import LyricsFilter

lyrics = await yt.get_lyrics(
    video_id,
    lyrics_filter=[LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION],
)

for line in lyrics.lines:
    print(line.text)
    print("  ", line.pronunciation)
    print("  ", line.translation)
```

- Pass one `LyricsFilter` member or a list of them. Plain strings such as
  `"translation"` raise `TypeError`.
- Each variant costs one extra request, made concurrently. With no filter,
  none are made.
- They're only available with synced lyrics, and only for tracks that offer
  them. Check `lyrics.has_pronunciation` / `lyrics.has_translation`.
- `lyrics.translation_source` names the translator (e.g.
  `"Translated by Google"`).
- Instrumental lines such as `♪` have no pronunciation or translation; their
  fields stay `None`.
- If a variant's request fails, the lyrics are still returned, just without
  that variant.

## Exporting to LRC and SRT

Synced lyrics can be written out as [LRC](https://en.wikipedia.org/wiki/LRC_(file_format))
(for music players) or [SRT](https://en.wikipedia.org/wiki/SubRip) subtitles:

```python
from pathlib import Path
from aioytm import LyricsMode

if lyrics and lyrics.synced:
    Path("song.lrc").write_text(lyrics.to_lrc(), encoding="utf-8")
    Path("song.srt").write_text(lyrics.to_srt(), encoding="utf-8")

    if lyrics.has_translation:
        Path("song.en.srt").write_text(lyrics.to_srt(mode=LyricsMode.TRANSLATION), encoding="utf-8")
```

```text title="song.lrc"
[00:12.34]First line of the song
[00:15.80]Second line
```

`mode` picks which text is written:

| Mode | Text |
| ---- | ---- |
| `LyricsMode.ORIGINAL` (default) | The original lyrics. |
| `LyricsMode.PRONUNCIATION` | The pronunciation, where available. |
| `LyricsMode.TRANSLATION` | The translation, where available. |

Lines without a pronunciation or translation (instrumental lines) fall back
to the original text, so the timing stays intact.

`to_lrc()` and `to_srt()` raise:

- `ValueError` for plain (unsynced) lyrics, or when the chosen mode wasn't
  fetched or isn't available for this track;
- `TypeError` when `mode` is a plain string instead of a `LyricsMode`.

## Lyrics ID

`lyrics.lyrics_id` is YouTube Music's internal ID for the lyrics. If you only
need to know whether a track has lyrics, `get_lyrics_id()` costs one request
instead of two:

```python
has_lyrics = await yt.get_lyrics_id(video_id) is not None
```
