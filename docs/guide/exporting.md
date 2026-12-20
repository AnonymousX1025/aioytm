# Exporting results

## As dictionaries and JSON

Every result object has `to_dict()`, which returns plain `dict`s, `list`s,
strings, numbers, booleans and `None` — ready for `json.dumps()`, a database
or a web response.

```python
import json

songs = await yt.search("levitating", limit=3)
print(json.dumps([song.to_dict() for song in songs], indent=2, ensure_ascii=False))
```

Each song comes out like this:

```json
{
  "title": "Levitating",
  "video_id": "TUVcZfQe-Kw",
  "artists": [{"name": "Dua Lipa", "id": "UCedvOgsKFzcK3hA5taf3KoQ", "url": "https://music.youtube.com/channel/UCedvOgsKFzcK3hA5taf3KoQ"}],
  "album": {"name": "Future Nostalgia", "id": "MPREb_…", "url": "https://music.youtube.com/browse/MPREb_…"},
  "duration": "3:24",
  "duration_seconds": 204,
  "views": "1.1B views",
  "video_type": "MUSIC_VIDEO_TYPE_ATV",
  "radio_id": "RDAMVM…",
  "credits_id": "MPTC…",
  "share_id": "…",
  "explicit": false,
  "thumbnail": "https://lh3.googleusercontent.com/…=s0",
  "url": "https://music.youtube.com/watch?v=TUVcZfQe-Kw",
  "radio_url": "https://music.youtube.com/watch?v=TUVcZfQe-Kw&list=RDAMVM…"
}
```

What `to_dict()` does:

- includes every field, in the order the model declares them;
- converts nested objects too (an album's `tracks`, a song's `artists`);
- adds the computed properties such as `url`, `thumbnail`, `radio_url` and
  `playlist_url`;
- replaces the raw `thumbnails` list with the single best `thumbnail` URL.

## Thumbnails

Models with artwork keep every size YouTube offered in `thumbnails` (a list
of `{"url", "width", "height"}` dicts) and expose the best one as
`thumbnail`. For images hosted on `googleusercontent.com`, `thumbnail` is
rewritten to request the original, full-resolution image (`=s0`).

```python
song.thumbnail  # full-resolution URL
song.thumbnails  # every size, as returned by YouTube
```

## Lyrics

`Lyrics.to_dict()` returns the text and each line's timing. A line's
`pronunciation` and `translation` keys appear only when they were fetched.
To export lyrics as LRC or SRT files, see
[Lyrics → Exporting](lyrics.md#exporting-to-lrc-and-srt).
