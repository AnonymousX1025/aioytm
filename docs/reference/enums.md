# Enums

```python
from aioytm import LyricsFilter, LyricsMode, PlaylistFilter
```

All three are `StrEnum`s, so a member compares equal to its string value
(`PlaylistFilter.ALL == "all"`). Even so, every argument that takes one of
these enums requires a **member**. A plain string raises `TypeError`, which
catches typos straight away instead of returning surprising results.

To turn user input (e.g. a command-line argument) into a member, call the
enum:

```python
PlaylistFilter("community")  # PlaylistFilter.COMMUNITY
PlaylistFilter("nonsense")  # ValueError
```

## `PlaylistFilter` { #playlistfilter }

Which playlists [`search_playlists()`](client.md#search_playlists) returns.

| Member | Value | Meaning |
| ------ | ----- | ------- |
| `FEATURED` | `"featured"` | Playlists made by YouTube Music (default). |
| `COMMUNITY` | `"community"` | Playlists made by users. |
| `ALL` | `"all"` | Featured first, then community. |

## `LyricsFilter` { #lyricsfilter }

Extra lyrics variants for [`get_lyrics()`](client.md#get_lyrics). Pass one
member or a list.

| Member | Value | Meaning |
| ------ | ----- | ------- |
| `PRONUNCIATION` | `"pronunciation"` | Romanised pronunciation of each line. |
| `TRANSLATION` | `"translation"` | Translation of each line. |

## `LyricsMode` { #lyricsmode }

Which text [`Lyrics.to_lrc()` and `Lyrics.to_srt()`](models.md#lyrics) write.

| Member | Value | Meaning |
| ------ | ----- | ------- |
| `ORIGINAL` | `"original"` | The original lyrics (default). |
| `PRONUNCIATION` | `"pronunciation"` | The pronunciation. |
| `TRANSLATION` | `"translation"` | The translation. |
