# Artists

[`get_artist()`](../reference/client.md#get_artist) returns an artist's page
as an [`ArtistDetails`](../reference/models.md#artistdetails) object.

```python
artist = await yt.get_artist("UCZU9T1ceaOgwfLRq7OKFU4Q")

print(artist.name, artist.subscribers, artist.monthly_audience)
print(artist.description)

for song in artist.top_songs:
    print(" ", song.title)
for album in artist.albums:
    print(" ", album.year, album.title)
```

The page is always fetched in English, whatever language the client uses,
because its sections are recognised by their English titles.

## Which ID to pass

Any of these work:

- an artist `id` from [`search_artists()`](search.md#artists), or from
  `song.artists[0].id`;
- a channel URL: `https://music.youtube.com/channel/UC…` or
  `https://www.youtube.com/channel/UC…`.

Anything else raises [`InvalidURLError`](../reference/exceptions.md).

```python
artist_id = (await yt.search_artists("dua lipa", limit=1))[0].id
artist = await yt.get_artist(artist_id)
```

## What's on the page

| Field | Contents |
| ----- | -------- |
| `top_songs` | The "Top songs" list (usually 5). |
| `albums` | Albums, as `AlbumResult`. |
| `singles` | Singles and EPs, as `AlbumResult`. |
| `playlists` | Playlists featuring the artist, as `PlaylistResult`. |
| `related_artists` | "Fans might also like", as `ArtistResult`. |
| `description` | The bio, or `None`. |
| `subscribers`, `monthly_audience` | Display text such as `"12.3M"`. |
| `thumbnail` | The largest available artist image. |

## Complete discographies

The page itself only shows the first few albums, singles and playlists. By
default (`expand=True`) aioytm opens each section's "See all" page too, so
these lists are complete. That costs up to three extra requests, made at the
same time.

For a single, faster request with only what the page shows:

```python
artist = await yt.get_artist(artist_id, expand=False)
```

If one of the extra requests fails, that section keeps its shorter list
instead of failing the whole call.

## All of an artist's songs

`top_songs` is short. The full song list is a playlist, which
`ArtistDetails` points to:

```python
artist = await yt.get_artist(artist_id)

if artist.songs_playlist_id:
    songs = await yt.get_playlist(
        artist.songs_playlist_id,
        browse_params=artist.songs_browse_params,
    )
    print(len(songs.tracks), "songs")
```

See [Playlists](playlists.md) for paging and limits.

## Following links

Results on the page link onward:

```python
first_album = await yt.get_album(artist.albums[0].id)
similar = await yt.get_artist(artist.related_artists[0].id)
```
