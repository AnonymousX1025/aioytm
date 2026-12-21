# Models

Every result is a slotted [dataclass](https://docs.python.org/3/library/dataclasses.html).
All of them have `to_dict()` (see [Exporting results](../guide/exporting.md)),
and those with artwork have `thumbnails` (every size) and `thumbnail` (the
best one, at full resolution).

```python
from aioytm import (
    Song,
    Artist,
    Album,
    ArtistResult,
    AlbumResult,
    PlaylistResult,
    ArtistDetails,
    AlbumDetails,
    AlbumTrack,
    PlaylistDetails,
    PlaylistTrack,
    Lyrics,
    LyricLine,
)
```

| Model | Returned by |
| ----- | ----------- |
| [`Song`](#song) | `search()`, `ArtistDetails.top_songs` |
| [`ArtistResult`](#artistresult) | `search_artists()`, `ArtistDetails.related_artists` |
| [`AlbumResult`](#albumresult) | `search_albums()`, `ArtistDetails.albums` / `.singles`, `AlbumDetails.other_versions` |
| [`PlaylistResult`](#playlistresult) | `search_playlists()`, `ArtistDetails.playlists` |
| [`ArtistDetails`](#artistdetails) | `get_artist()` |
| [`AlbumDetails`](#albumdetails) / [`AlbumTrack`](#albumtrack) | `get_album()` |
| [`PlaylistDetails`](#playlistdetails) / [`PlaylistTrack`](#playlisttrack) | `get_playlist()` |
| [`Lyrics`](#lyrics) / [`LyricLine`](#lyricline) | `get_lyrics()` |

## `Song` { #song }

A track. Returned by `search()` and in `ArtistDetails.top_songs`, and the
base class of [`AlbumTrack`](#albumtrack) and [`PlaylistTrack`](#playlisttrack),
so everything below applies to those too.

```python
songs = await yt.search("blinding lights", limit=1)
song = songs[0]

song.id  # "4NRXx6U8ABQ"
song.title  # "Blinding Lights"
[artist.name for artist in song.artists]  # ["The Weeknd"]
song.album.name if song.album else None  # "After Hours"
song.duration, song.duration_seconds  # ("3:21", 201)
song.url  # "https://music.youtube.com/watch?v=4NRXx6U8ABQ"
```

### Fields { #song-fields }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `str` | The track's title. |
| `id` | `str` | 11-character YouTube video ID. Pass it to `get_lyrics()`, `get_lyrics_id()` or `player_raw()`. |
| `artists` | `list[Artist]` | The credited [artists](#artist-and-album), in order. |
| `album` | `Album \| None` | The [album](#artist-and-album) the track is on, if known. |
| `duration` | `str \| None` | Display length, e.g. `"3:45"`. |
| `duration_seconds` | `int \| None` | The same length in seconds. |
| `views` | `str \| None` | e.g. `"2.5M views"`. |
| `video_type` | `str \| None` | e.g. `"MUSIC_VIDEO_TYPE_ATV"` (audio track) or `"MUSIC_VIDEO_TYPE_OMV"` (official video). |
| `radio_id` | `str \| None` | ID of the track's radio (an endless mix). |
| `credits_id` | `str \| None` | Browse ID of the track's credits page. |
| `share_id` | `str \| None` | Serialized share entity. |
| `explicit` | `bool` | Whether the track is marked explicit. |
| `thumbnails` | `list[dict]` | Every artwork size, each `{"url", "width", "height"}`. |

### Properties { #song-properties }

| Property | Description |
| -------- | ----------- |
| `url` | `https://music.youtube.com/watch?v=<id>` |
| `radio_url` | The track's radio, or `None` when there's no `radio_id`. |
| `thumbnail` | Best thumbnail URL at full resolution, or `None`. |

### Methods { #song-methods }

| Method | Description |
| ------ | ----------- |
| `to_dict() -> dict` | Plain data: every field except `thumbnails`, plus `thumbnail`, `url` and `radio_url`. See [Exporting results](../guide/exporting.md). |

!!! warning "Changed in 0.2.0: `video_id` was renamed to `id`"

    `Song.video_id` is now `Song.id`, matching `Artist.id`, `AlbumResult.id`
    and the other models. `song.video_id` no longer exists and raises
    `AttributeError`. Construct songs with `Song(title=..., id=...)`, and
    read `"id"` from `to_dict()` output.

## `Artist` and `Album` { #artist-and-album }

Small references to an artist or album, used inside other models
(`Song.artists`, `Song.album`, `PlaylistDetails.owner`, …).

| Field | Type | Description |
| ----- | ---- | ----------- |
| `name` | `str` | |
| `id` | `str \| None` | Browse ID; `None` when there's no page (e.g. "Various Artists"). |
| `url` | `str \| None` | The page's URL, or `None`. |

## `ArtistResult` { #artistresult }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `name` | `str` | |
| `id` | `str \| None` | Pass to `get_artist()`. |
| `subscribers` | `str \| None` | e.g. `"12.3M"`. |
| `monthly_audience` | `str \| None` | e.g. `"45.6M"`. |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `thumbnail`.

## `AlbumResult` { #albumresult }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `str` | |
| `id` | `str \| None` | `MPRE…`; pass to `get_album()`. |
| `type` | `str \| None` | `"Album"`, `"Single"` or `"EP"`. |
| `year` | `str \| None` | e.g. `"2021"`. |
| `artists` | `list[Artist]` | |
| `playlist_id` | `str \| None` | The album's play queue. |
| `explicit` | `bool` | |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `playlist_url`, `thumbnail`.

## `PlaylistResult` { #playlistresult }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `str` | |
| `id` | `str` | Pass to `get_playlist()`. |
| `owner` | `str \| None` | Creator's name. |
| `owner_id` | `str \| None` | Creator's channel ID. |
| `views` | `str \| None` | e.g. `"1.2M views"`. |
| `track_count` | `int \| None` | |
| `category` | `str \| None` | `"featured"` or `"community"` (search results only). |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `thumbnail`.

## `ArtistDetails` { #artistdetails }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `name` | `str` | |
| `id` | `str` | |
| `description` | `str \| None` | The bio. |
| `subscribers` | `str \| None` | |
| `monthly_audience` | `str \| None` | |
| `songs_playlist_id` | `str \| None` | Playlist of all the artist's songs. |
| `songs_browse_id` | `str \| None` | The same, as a `VL…` browse ID. |
| `songs_browse_params` | `str \| None` | Pass as `get_playlist(browse_params=…)`. |
| `top_songs` | `list[Song]` | |
| `albums` | `list[AlbumResult]` | |
| `singles` | `list[AlbumResult]` | Singles and EPs. |
| `playlists` | `list[PlaylistResult]` | |
| `related_artists` | `list[ArtistResult]` | |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `thumbnail`.

## `AlbumDetails` { #albumdetails }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `str` | |
| `id` | `str` | |
| `playlist_id` | `str \| None` | The album's play queue. |
| `type` | `str \| None` | `"Album"`, `"Single"` or `"EP"`. |
| `year` | `str \| None` | |
| `artists` | `list[Artist]` | |
| `description` | `str \| None` | |
| `track_count` | `int \| None` | |
| `duration` | `str \| None` | Display text, e.g. `"42 minutes"`. |
| `duration_seconds` | `int \| None` | Sum of track lengths, if all are known. |
| `explicit` | `bool` | The album or any track is explicit. |
| `tracks` | `list[AlbumTrack]` | |
| `other_versions` | `list[AlbumResult]` | Other editions of this release. |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `playlist_url`, `thumbnail`.

## `AlbumTrack` { #albumtrack }

A [`Song`](#song) with:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `track_number` | `int \| None` | |
| `available` | `bool` | `False` if the track can no longer be played. |

## `PlaylistDetails` { #playlistdetails }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `str` | |
| `id` | `str` | Without the `VL` prefix. |
| `description` | `str \| None` | |
| `owner` | `Artist \| None` | |
| `views` | `str \| None` | |
| `year` | `str \| None` | |
| `track_count` | `int \| None` | As stated by YouTube Music. |
| `duration` | `str \| None` | Display text. |
| `duration_seconds` | `int \| None` | Set only when `complete` and every length is known. |
| `tracks` | `list[PlaylistTrack]` | |
| `unavailable_count` | `int` | Deleted or private videos left out of `tracks`. |
| `complete` | `bool` | Whether `tracks` is the entire playlist. |
| `thumbnails` | `list[dict]` | |

Properties: `url`, `thumbnail`.

## `PlaylistTrack` { #playlisttrack }

A [`Song`](#song) with:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `position` | `int` | 1-based position in the playlist. |
| `playlist_set_video_id` | `str \| None` | ID of this entry in the playlist. |
| `available` | `bool` | `False` if greyed out (e.g. unavailable in your region). |

## `Lyrics` { #lyrics }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `synced` | `bool` | Whether lines have timings. |
| `text` | `str` | The full lyrics. |
| `lines` | `list[LyricLine]` | |
| `source` | `str \| None` | Provider, e.g. `"LyricFind"`. |
| `video_id` | `str` | |
| `lyrics_id` | `str` | |
| `translation_source` | `str \| None` | Translator, when a translation was requested and offered. |

| Property | Description |
| -------- | ----------- |
| `has_pronunciation` | Any line has a pronunciation. |
| `has_translation` | Any line has a translation. |

| Method | Description |
| ------ | ----------- |
| `to_lrc(mode=LyricsMode.ORIGINAL) -> str` | LRC text. |
| `to_srt(mode=LyricsMode.ORIGINAL) -> str` | SRT subtitles. |
| `to_dict() -> dict` | Plain data. |

`to_lrc()` and `to_srt()` raise `ValueError` for unsynced lyrics or an
unavailable mode, and `TypeError` if `mode` isn't a
[`LyricsMode`](enums.md#lyricsmode). See
[Lyrics → Exporting](../guide/lyrics.md#exporting-to-lrc-and-srt).

## `LyricLine` { #lyricline }

| Field | Type | Description |
| ----- | ---- | ----------- |
| `text` | `str` | |
| `start_ms` | `int \| None` | Start time in milliseconds; `None` for unsynced lyrics. |
| `end_ms` | `int \| None` | End time in milliseconds. |
| `pronunciation` | `str \| None` | |
| `translation` | `str \| None` | |
