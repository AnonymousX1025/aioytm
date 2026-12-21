# Changelog

All notable changes to this project are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project follows [Semantic Versioning](https://semver.org/). While
the version is below 1.0, a minor release may contain breaking changes.

## [0.2.0] - 2026-12-21

### Changed

- **Breaking:** `Song.video_id` is renamed to `Song.id`, matching `id` on
  `Artist`, `Album`, `AlbumResult`, `PlaylistResult` and the details
  models. This also applies to `AlbumTrack` and `PlaylistTrack`, which
  extend `Song`. Create songs with `Song(title=..., id=...)`, and read
  `"id"` instead of `"video_id"` from `to_dict()`.
  There is no alias: `song.video_id` now raises `AttributeError`.
  `Lyrics.video_id` and `PlaylistTrack.playlist_set_video_id` are
  unchanged.

### Fixed

- The visitor-ID lookup could never get an ID in the EU, where
  music.youtube.com redirects to a cookie-consent page. That request now
  sends a consent cookie (`SOCS=CAI`) and gets the home page. API
  requests and your session's cookie jar are unaffected.

### Documentation

- The `Song` reference now lists every field, property and method with
  an example, and the search guide links to it with a summary of the
  most useful attributes.

## [0.1.1] - 2026-12-21

### Fixed

- `get_artist()` returned empty sections when the client's `language`
  wasn't English. The artist page is now always requested in English.
- The client's own session now honours the `HTTP_PROXY`, `HTTPS_PROXY`
  and `NO_PROXY` environment variables.
- The visitor-ID lookup now uses the client's `timeout` instead of a
  fixed 10 seconds.
- `get_playlist()` now rejects a `limit` that isn't a positive integer,
  instead of making a request and returning no tracks for `limit=0`.

## [0.1.0] - 2026-12-20

First release.

### Added

- `YTMusic`, an async client for YouTube Music built on `aiohttp`, usable
  as an async context manager or with an existing `aiohttp.ClientSession`.
- Search for songs, artists, albums/singles/EPs and playlists, following
  pagination automatically. `search()` also resolves a video URL or ID
  directly to that song.
- Playlist search by `PlaylistFilter.FEATURED`, `COMMUNITY` or `ALL`
  (both searched concurrently, featured results first).
- `get_artist()`: bio, subscribers, top songs, albums, singles & EPs,
  playlists and related artists, with partly-shown sections expanded
  concurrently.
- `get_album()`: album/single/EP details with the full track list and
  other versions.
- `get_playlist()`: playlist details with every track, following
  continuations, and `complete` / `unavailable_count` to tell whether the
  track list is whole.
- `get_lyrics()`: synced (timed) lyrics with a plain-text fallback, and
  optional pronunciation and translation via `LyricsFilter`.
- Lyrics export to LRC and SRT, choosing the text with `LyricsMode`.
- Typed, slotted dataclass results with `to_dict()` for JSON output, and
  a `py.typed` marker for type checkers.
- An exception hierarchy rooted at `MusicSearchError`: `InvalidURLError`,
  `InvalidResponseError`, `NetworkError`, `HTTPError` and
  `RateLimitedError`, so `aiohttp` errors never leak out.
- Automatic retries on 429, 5xx and connection errors, with jittered
  exponential backoff that honours `Retry-After` (capped by
  `max_retry_after`).
- A cached visitor ID for the web client, with failed lookups remembered
  for 5 minutes instead of retried on every request.
- `web_client_version` / `android_client_version` (and the
  `AIOYTM_WEB_CLIENT_VERSION` / `AIOYTM_ANDROID_CLIENT_VERSION` environment
  variables) to override the InnerTube client versions without a new
  release.
- Optional `speed` extra (`pip install "aioytm[speed]"`) that parses
  responses with `orjson`.

[0.2.0]: https://github.com/AnonymousX1025/aioytm/releases/tag/v0.2.0
[0.1.1]: https://github.com/AnonymousX1025/aioytm/releases/tag/v0.1.1
[0.1.0]: https://github.com/AnonymousX1025/aioytm/releases/tag/v0.1.0
