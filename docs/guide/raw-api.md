# Raw API access

The parsed methods cover the common cases. For anything else, the requests
they make are available directly. These return the raw InnerTube response as
a `dict`, without any parsing.

!!! warning

    Raw responses are YouTube's internal format. It is undocumented, deeply
    nested, and changes without notice. Prefer the parsed methods where they
    cover what you need.

| Method | Request |
| ------ | ------- |
| `search_raw(query, songs_only=True, *, params=None)` | `search`. `params` is a search filter token; by default the songs filter is used. Pass `songs_only=False` for unfiltered results. |
| `get_continuation(token)` | The next page of a search. |
| `player_raw(video_id)` | `player`: a video's details and playability. |
| `browse_raw(browse_id, *, params=None, click_tracking=None, original_url=None)` | `browse`: any artist, album, playlist (`VL…`) or other page. |
| `playlist_continuation_raw(continuation)` | The next page of a playlist. |
| `lyrics_next_raw(video_id)` | `next`: the "Up next" panel, which links to the lyrics. |
| `lyrics_browse_raw(lyrics_id, *, timed)` | `browse` for lyrics; `timed=True` sends it as the Android client to get synced lyrics. |
| `lyrics_continuation_raw(token)` | A pronunciation or translation track. |

Errors are the same as for the parsed methods: see
[Error handling](errors.md).

## Example: unfiltered search

```python
response = await yt.search_raw("radiohead", songs_only=False)
print(response.keys())  # explore the structure from here
```

The unfiltered search returns every result type (top result, songs, videos,
albums, artists, playlists, episodes) in separate shelves.

## Example: parse a raw page yourself

The parsers used internally are importable too:

```python
from aioytm.parsers import SongParser

response = await yt.search_raw("radiohead")
songs = SongParser().parse_songs(response)
```

## Any endpoint

`yt.http.request()` sends a request to any InnerTube endpoint, with the
client context, visitor ID, API key and retries handled for you:

```python
data = await yt.http.request("music/get_search_suggestions", payload={"input": "radioh"})
```

Pass `profile=yt.http.android_client` to send it as the Android client.
