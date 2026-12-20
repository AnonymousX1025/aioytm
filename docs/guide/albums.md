# Albums

[`get_album()`](../reference/client.md#get_album) returns an album, single or
EP with its full track list, as an
[`AlbumDetails`](../reference/models.md#albumdetails) object.

```python
album = await yt.get_album("MPREb_4pL8gzRtw1p")

print(f"{album.title} ({album.type}, {album.year}) by {', '.join(a.name for a in album.artists)}")
print(f"{album.track_count} tracks, {album.duration}")

for track in album.tracks:
    print(f"{track.track_number:>2}. {track.title}  {track.duration}")
```

## Which ID to pass

- an album `id` from [`search_albums()`](search.md#albums-singles-and-eps),
  `ArtistDetails.albums` / `.singles`, or `song.album.id` — these start with
  `MPRE`;
- a browse URL: `https://music.youtube.com/browse/MPRE…`.

Anything else raises [`InvalidURLError`](../reference/exceptions.md).

## Tracks

Each track is an [`AlbumTrack`](../reference/models.md#albumtrack): a `Song`
plus `track_number` and `available`.

- Album pages don't repeat the album, artists or artwork on every row, so
  aioytm fills them in from the album: every track's `album` is the album,
  and tracks with no artists or artwork of their own get the album's.
- A track that is no longer playable is still listed, with
  `available=False`, so track numbers stay correct.

```python
playable = [track for track in album.tracks if track.available]
```

## Duration

`duration` is the text YouTube Music shows (e.g. `"42 minutes"`).
`duration_seconds` is the sum of the track lengths, or `None` if any track's
length is unknown.

## Playing the album

`playlist_id` is the album's play queue, and `playlist_url` a link to it:

```python
print(album.playlist_url)  # https://music.youtube.com/playlist?list=OLAK5uy_…
```

## Other versions

`other_versions` lists other editions of the same release (deluxe,
explicit/clean, remasters) as `AlbumResult` objects.

## Explicit content

`explicit` is `True` if the album or any of its tracks carries the explicit
badge. Each track has its own `explicit` flag too.
