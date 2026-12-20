# Playlists

[`get_playlist()`](../reference/client.md#get_playlist) returns a playlist's
details and tracks as a
[`PlaylistDetails`](../reference/models.md#playlistdetails) object,
fetching further pages automatically.

```python
playlist = await yt.get_playlist(
    "https://music.youtube.com/playlist?list=RDCLAK5uy_kmPRjHDECIcuVwnKsx2Ng7fyNgFKWNJFs"
)

print(playlist.title, "by", playlist.owner and playlist.owner.name)
print(len(playlist.tracks), "tracks")

for track in playlist.tracks[:10]:
    print(f"{track.position:>3}. {track.title}")
```

## Which ID to pass

- a playlist ID, with or without the `VL` prefix (`PL…`, `RDCLAK…`,
  `OLAK5uy_…`);
- any `music.youtube.com` or `youtube.com` URL with a `list=` parameter,
  including `watch?v=…&list=…` links.

## Big playlists

YouTube Music returns about 100 tracks per page. By default every page is
fetched, up to `max_pages=100` (around 10,000 tracks). Since each page needs
the previous one's token, pages are fetched one after another.

```python
# Only the first 50 tracks (stops fetching pages once it has them):
playlist = await yt.get_playlist(playlist_id, limit=50)

# Just the first page, one request:
playlist = await yt.get_playlist(playlist_id, fetch_all=False)

# Allow more than 100 pages:
playlist = await yt.get_playlist(playlist_id, max_pages=500)
```

## Is the track list complete?

`complete` is `True` only when every page was fetched **and** the number of
tracks matches the playlist's stated `track_count`. It's `False` when
`limit` or `fetch_all=False` cut the list short, when `max_pages` was
reached, or when a page failed to load (the tracks fetched so far are still
returned).

```python
if not playlist.complete:
    print(f"Got {len(playlist.tracks)} of {playlist.track_count} tracks")
```

## Unavailable tracks

Deleted and private videos have no video ID and can't be played. They are
left out of `tracks` and counted in `unavailable_count` instead. They still
take up a `position`, so positions match what YouTube Music shows.

Tracks that exist but are greyed out (e.g. blocked in your country) stay in
`tracks` with `available=False`.

## Track fields

Each track is a [`PlaylistTrack`](../reference/models.md#playlisttrack): a
`Song` plus `position`, `available` and `playlist_set_video_id` (the ID of
that entry in the playlist, which tells duplicates apart).

## Duration

`duration_seconds` is the total length of all tracks, set only when the list
is `complete` and every track's length is known. `duration` is YouTube
Music's own text (e.g. `"6+ hours"`).
