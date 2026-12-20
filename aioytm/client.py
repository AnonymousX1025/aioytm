import asyncio
import logging
import re
from urllib.parse import parse_qs, unquote, urlsplit

import aiohttp

from .constants import (
    ALBUM_FILTER,
    ARTIST_FILTER,
    DEFAULT_COUNTRY,
    DEFAULT_LANGUAGE,
    DEFAULT_MAX_PAGES,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
    DEFAULT_VISITOR_TTL,
    MAX_RETRY_AFTER,
    PLAYLIST_FILTERS,
    SONG_FILTER,
)
from .enums import LyricsFilter, PlaylistFilter
from .exceptions import InvalidResponseError, InvalidURLError, MusicSearchError
from .innertube import AiohttpClient
from .models import (
    AlbumDetails,
    AlbumResult,
    ArtistDetails,
    ArtistResult,
    Lyrics,
    PlaylistDetails,
    PlaylistResult,
    Song,
)
from .parsers import DetailsParser, LyricsParser, ResultParser, SongParser
from .utils.urls import VIDEO_ID_PATTERN, extract_video_id

logger = logging.getLogger(__name__)

_BROWSE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{10,64}")
_BROWSE_HOSTS = ("music.youtube.com", "youtube.com", "www.youtube.com", "m.youtube.com")


_PLAYLIST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]+")


def _extract_playlist_id(value: str) -> str:
    """Accept a playlist ID (with or without `VL`) or a URL with a `list=` parameter."""

    if not isinstance(value, str) or not value.strip():
        raise InvalidURLError("Invalid playlist ID or URL")

    value = value.strip()

    if value.startswith(("http://", "https://")):
        parts = urlsplit(value)

        if (parts.hostname or "").lower() not in _BROWSE_HOSTS:
            raise InvalidURLError("Invalid playlist ID or URL")

        values = parse_qs(parts.query).get("list")

        if not values:
            raise InvalidURLError("Playlist URL does not contain a list ID")

        value = values[0]

    value = value.removeprefix("VL")

    if not _PLAYLIST_ID_PATTERN.fullmatch(value):
        raise InvalidURLError("Invalid playlist ID or URL")

    return value


def _extract_browse_id(value: str, label: str, prefix: str | None = None) -> str:
    """Accept a bare browse ID or a `/channel/<id>` / `/browse/<id>` URL."""

    if not isinstance(value, str) or not value.strip():
        raise InvalidURLError(f"Invalid {label} ID or URL")

    value = value.strip()
    browse_id = None

    if _BROWSE_ID_PATTERN.fullmatch(value):
        browse_id = value

    else:
        parts = urlsplit(value)
        segments = [segment for segment in parts.path.split("/") if segment]

        if (
            parts.scheme in ("http", "https")
            and (parts.hostname or "").lower() in _BROWSE_HOSTS
            and len(segments) >= 2
            and segments[-2] in ("channel", "browse")
            and _BROWSE_ID_PATTERN.fullmatch(segments[-1])
        ):
            browse_id = segments[-1]

    if browse_id is None or (prefix and not browse_id.startswith(prefix)):
        raise InvalidURLError(f"Invalid {label} ID or URL")

    return browse_id


_LYRICS_FILTER_ERROR = (
    "lyrics_filter must be a LyricsFilter member (LyricsFilter.PRONUNCIATION "
    "or LyricsFilter.TRANSLATION) or a list of them, not a plain string"
)


def _normalize_lyrics_filter(
    lyrics_filter: LyricsFilter | list[LyricsFilter] | None,
) -> set[LyricsFilter]:
    """Coerce `get_lyrics(lyrics_filter=...)` into a set of `LyricsFilter` members.

    Accepts a single member or an iterable of members; raises `TypeError`
    for plain strings (even `"translation"`) and anything else.
    """

    if lyrics_filter is None:
        return set()

    if isinstance(lyrics_filter, LyricsFilter):
        return {lyrics_filter}

    if isinstance(lyrics_filter, (str, bytes)):
        raise TypeError(_LYRICS_FILTER_ERROR)

    try:
        items = list(lyrics_filter)
    except TypeError:
        raise TypeError(_LYRICS_FILTER_ERROR) from None

    if not all(isinstance(item, LyricsFilter) for item in items):
        raise TypeError(_LYRICS_FILTER_ERROR)

    return set(items)


class YTMusic:
    """An async client for searching and fetching metadata from YouTube Music.

    Usage:

        async with YTMusic() as yt:
            songs = await yt.search("deja vu olivia rodrigo")
            lyrics = await yt.get_lyrics(songs[0].video_id)

    A video/song URL or bare video ID passed to `search()` or
    `get_lyrics()` is resolved directly instead of running a text search.
    """

    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        country: str = DEFAULT_COUNTRY,
        session: aiohttp.ClientSession | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        use_visitor: bool = True,
        visitor_ttl: float = DEFAULT_VISITOR_TTL,
        max_pages: int = DEFAULT_MAX_PAGES,
        web_client_version: str | None = None,
        android_client_version: str | None = None,
        max_retry_after: float = MAX_RETRY_AFTER,
    ):
        """Create a client.

        `web_client_version` / `android_client_version` override the
        built-in InnerTube client versions (also settable with the
        `AIOYTM_WEB_CLIENT_VERSION` / `AIOYTM_ANDROID_CLIENT_VERSION`
        environment variables) for when YouTube stops accepting them.
        A 429 whose `Retry-After` exceeds `max_retry_after` seconds is
        raised as `RateLimitedError` instead of being waited out.
        """

        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        self.language = language
        self.country = country
        self.max_pages = max_pages

        self.parser = SongParser()
        self.lyrics_parser = LyricsParser()
        self.result_parser = ResultParser()
        self.details_parser = DetailsParser()

        self.http = AiohttpClient(
            language=language,
            country=country,
            session=session,
            timeout=timeout,
            retries=retries,
            use_visitor=use_visitor,
            visitor_ttl=visitor_ttl,
            web_client_version=web_client_version,
            android_client_version=android_client_version,
            max_retry_after=max_retry_after,
        )

    @property
    def visitor_id(self) -> str | None:
        return self.http.visitor_id

    @property
    def closed(self) -> bool:
        return self.http.closed

    @staticmethod
    def extract_video_id(value: str) -> str | None:
        """Extract a video ID from a bare ID or YouTube URL, or `None` if neither."""

        return extract_video_id(value)

    async def get_visitor_id(self, force: bool = False) -> str | None:
        return await self.http.get_visitor_id(force=force)

    async def search_raw(
        self,
        query: str,
        songs_only: bool = True,
        *,
        params: str | None = None,
    ) -> dict:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty")

        payload = {"query": query.strip()}

        if params:
            payload["params"] = params
        elif songs_only:
            payload["params"] = SONG_FILTER

        return await self.http.request(endpoint="search", payload=payload)

    async def player_raw(self, video_id: str) -> dict:
        if not isinstance(video_id, str) or not VIDEO_ID_PATTERN.fullmatch(video_id):
            raise InvalidURLError("Invalid video ID")

        return await self.http.request(endpoint="player", payload={"videoId": video_id})

    async def get_continuation(self, token: str) -> dict:
        return await self.http.request(endpoint="search", params={"continuation": unquote(token)})

    async def _search_paged(self, query: str, params: str, parse, key, limit: int) -> list:
        """Run a filtered search and follow continuations until `limit` results.

        `parse` turns a response into a list of results and `key` returns
        the identifier used to drop duplicates across pages.
        """

        response = await self.search_raw(query, params=params)

        if "contents" not in response:
            raise InvalidResponseError("Unrecognized search response")

        results: list = []
        seen_keys = set()
        seen_tokens = set()

        for page in range(self.max_pages):
            for result in parse(response):
                identifier = key(result)

                if identifier in seen_keys:
                    continue

                seen_keys.add(identifier)
                results.append(result)

                if len(results) >= limit:
                    return results[:limit]

            if page + 1 >= self.max_pages:
                break

            token = self.result_parser.extract_continuation(response)

            if not token or token in seen_tokens:
                break

            seen_tokens.add(token)
            response = await self.get_continuation(token)

        return results[:limit]

    async def _search_query(self, query: str, limit: int) -> list[Song]:
        return await self._search_paged(
            query,
            SONG_FILTER,
            self.parser.parse_songs,
            lambda song: song.video_id,
            limit,
        )

    async def _search_video(self, video_id: str) -> list[Song]:
        response = await self.player_raw(video_id)
        details = response.get("videoDetails", {})

        if not details:
            playability = response.get("playabilityStatus", {})
            status = playability.get("status", "UNKNOWN")
            reason = playability.get("reason", "Metadata unavailable")

            raise MusicSearchError(f"{status}: {reason}")

        song = self.parser.parse_player(response)

        if song.video_id != video_id:
            raise InvalidResponseError("Returned video ID does not match request")

        return [song]

    async def search(self, query: str, limit: int = 10) -> list[Song]:
        """Search for songs, or resolve a single video URL/ID.

        If `query` is a YouTube video URL or bare video ID, this fetches
        and returns that one song instead of running a text search.
        """

        query = self._validate_search(query, limit)
        video_id = self.extract_video_id(query)

        if video_id:
            return await self._search_video(video_id)

        return await self._search_query(query, limit)

    @staticmethod
    def _validate_search(query: str, limit: int) -> str:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty")

        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Limit must be a positive integer")

        return query.strip()

    async def search_artists(self, query: str, limit: int = 10) -> list[ArtistResult]:
        """Search for artists by name."""

        query = self._validate_search(query, limit)

        return await self._search_paged(
            query,
            ARTIST_FILTER,
            self.result_parser.parse_artists,
            lambda artist: artist.id,
            limit,
        )

    async def search_albums(self, query: str, limit: int = 10) -> list[AlbumResult]:
        """Search for albums, singles and EPs."""

        query = self._validate_search(query, limit)

        return await self._search_paged(
            query,
            ALBUM_FILTER,
            self.result_parser.parse_albums,
            lambda album: album.id,
            limit,
        )

    async def search_playlists(
        self,
        query: str,
        playlist_filter: PlaylistFilter = PlaylistFilter.FEATURED,
        limit: int = 10,
    ) -> list[PlaylistResult]:
        """Search for playlists.

        `playlist_filter` is `PlaylistFilter.FEATURED` (YouTube Music's own
        playlists, the default), `PlaylistFilter.COMMUNITY` (user-made
        playlists) or `PlaylistFilter.ALL`, which returns featured
        results first and then community ones (both searches run
        concurrently). Must be a `PlaylistFilter` member — a plain string
        (even `"featured"`) is rejected with `TypeError`.
        """

        if not isinstance(playlist_filter, PlaylistFilter):
            raise TypeError(
                "playlist_filter must be a PlaylistFilter member "
                "(PlaylistFilter.FEATURED, PlaylistFilter.COMMUNITY or "
                "PlaylistFilter.ALL), not a plain string"
            )

        query = self._validate_search(query, limit)

        categories = (
            [PlaylistFilter.FEATURED, PlaylistFilter.COMMUNITY]
            if playlist_filter is PlaylistFilter.ALL
            else [playlist_filter]
        )

        def search(category: PlaylistFilter):
            return self._search_paged(
                query,
                PLAYLIST_FILTERS[category],
                lambda response: self.result_parser.parse_playlists(response, str(category)),
                lambda playlist: playlist.id,
                limit,
            )

        # Start every category at once; later ones are cancelled if the
        # earlier (higher-priority) ones already fill `limit`.
        tasks = [asyncio.ensure_future(search(category)) for category in categories]

        results: list[PlaylistResult] = []
        seen_ids = set()

        try:
            for task in tasks:
                if len(results) >= limit:
                    break

                for playlist in await task:
                    if playlist.id not in seen_ids:
                        seen_ids.add(playlist.id)
                        results.append(playlist)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()

            # Collect cancelled/failed tasks so no "exception never retrieved" warning leaks.
            await asyncio.gather(*tasks, return_exceptions=True)

        return results[:limit]

    async def playlist_continuation_raw(self, continuation: dict) -> dict:
        """Fetch the next page of a playlist from a `playlist_continuation()` result."""

        token = continuation["token"]
        click_tracking = continuation.get("click_tracking")

        context_extra = (
            {"clickTracking": {"clickTrackingParams": click_tracking}} if click_tracking else None
        )

        if continuation.get("type") == "command":
            return await self.http.request(
                endpoint="browse",
                payload={"continuation": token},
                context_extra=context_extra,
            )

        return await self.http.request(
            endpoint="browse",
            params={
                "continuation": unquote(token),
                "ctoken": unquote(token),
                "type": "next",
            },
            context_extra=context_extra,
        )

    async def get_playlist(
        self,
        playlist: str,
        limit: int | None = None,
        fetch_all: bool = True,
        max_pages: int = 100,
        browse_params: str | None = None,
    ) -> PlaylistDetails:
        """Fetch a playlist with its tracks.

        `playlist` is a playlist ID (with or without the `VL` prefix) or a
        URL containing `list=`. By default every page of tracks is
        fetched (up to `max_pages`); pass `limit` to stop after that many
        tracks, or `fetch_all=False` for just the first page.

        `PlaylistDetails.complete` tells you whether the track list is
        the whole playlist. Tracks that can't be played (deleted or
        private videos) are left out and counted in `unavailable_count`.
        """

        playlist_id = _extract_playlist_id(playlist)

        if limit is not None and (
            not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
        ):
            raise ValueError("Limit must be a positive integer or None")

        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        response = await self.browse_raw(f"VL{playlist_id}", params=browse_params)

        parser = self.details_parser
        details = parser.parse_playlist_header(response, playlist_id)

        shelf = parser.get_playlist_shelf(response)

        tracks = []
        unavailable = 0
        position = 0
        pages = 1
        reached_end = False
        seen_tokens = set()

        while shelf:
            page_tracks, skipped, position = parser.parse_playlist_tracks(shelf, position)

            tracks.extend(page_tracks)
            unavailable += skipped

            continuation = parser.playlist_continuation(shelf)

            if limit is not None and len(tracks) >= limit:
                break

            if not continuation:
                reached_end = True
                break

            if not fetch_all or pages >= max_pages:
                break

            if continuation["token"] in seen_tokens:
                break

            seen_tokens.add(continuation["token"])

            try:
                response = await self.playlist_continuation_raw(continuation)
            except MusicSearchError:
                logger.debug("Playlist continuation failed", exc_info=True)
                break

            pages += 1
            shelf = parser.get_playlist_shelf(response)

        if limit is not None and len(tracks) > limit:
            tracks = tracks[:limit]
            reached_end = False

        details.tracks = tracks
        details.unavailable_count = unavailable

        listed = len(tracks) + unavailable

        details.complete = reached_end and (
            details.track_count is None or details.track_count == listed
        )

        if details.track_count is None:
            details.track_count = listed if details.complete else None

        if (
            details.complete
            and tracks
            and all(track.duration_seconds is not None for track in tracks)
        ):
            details.duration_seconds = sum(track.duration_seconds for track in tracks)

        return details

    async def browse_raw(
        self,
        browse_id: str,
        *,
        params: str | None = None,
        click_tracking: str | None = None,
        original_url: str | None = None,
        language: str | None = None,
    ) -> dict:
        payload = {"browseId": browse_id}

        if params:
            payload["params"] = params

        context_extra = {}
        client = {}

        if original_url:
            client["originalUrl"] = original_url

        if language:
            client["hl"] = language

        if client:
            context_extra["client"] = client

        if click_tracking:
            context_extra["clickTracking"] = {"clickTrackingParams": click_tracking}

        return await self.http.request(
            endpoint="browse",
            payload=payload,
            context_extra=context_extra or None,
        )

    async def _fetch_section(self, target: str, more: dict) -> list | None:
        """Fetch a full "show all" artist section, or `None` on failure.

        The shorter carousel already parsed is kept when this fails.
        """

        browse_id = more["browse_id"]

        try:
            response = await self.browse_raw(
                browse_id,
                params=more.get("params"),
                click_tracking=more.get("click_tracking") if target == "playlists" else None,
                original_url=(
                    f"https://music.youtube.com/channel/{browse_id}"
                    if target == "playlists"
                    else None
                ),
            )
        except MusicSearchError:
            logger.debug("Expanded %s request failed", target, exc_info=True)
            return None

        if target == "playlists":
            items = self.details_parser.parse_playlist_items(response)
        else:
            items = self.details_parser.parse_discography(
                response, "Album" if target == "albums" else "Single"
            )

        return items or None

    async def get_artist(self, artist: str, expand: bool = True) -> ArtistDetails:
        """Fetch an artist page: bio, top songs, releases, playlists, related artists.

        `artist` is an artist browse ID (e.g. from `search_artists()`) or a
        music.youtube.com / youtube.com `/channel/<id>` URL.

        With `expand=True` (the default), sections that the page only
        partly shows (albums, singles & EPs, playlists) are fetched in
        full, costing up to three extra requests. Set `expand=False` for
        a single-request, shorter result.
        """

        artist_id = _extract_browse_id(artist, "artist")

        # Artist sections are recognised by their (English) titles, so the
        # page is always requested in English, whatever the client language.
        response = await self.browse_raw(artist_id, language="en")
        details = self.details_parser.parse_artist_page(response, artist_id)

        if expand:
            endpoints = self.details_parser.parse_more_endpoints(response)

            results = await asyncio.gather(
                *(self._fetch_section(target, more) for target, more in endpoints.items())
            )

            for target, items in zip(endpoints, results, strict=True):
                if items:
                    setattr(details, target, items)

        return details

    async def get_album(self, album: str) -> AlbumDetails:
        """Fetch an album, single or EP with its full track list.

        `album` is an album browse ID (starting with `MPRE`, e.g. from
        `search_albums()`) or a music.youtube.com `/browse/<id>` URL.
        """

        album_id = _extract_browse_id(album, "album", prefix="MPRE")

        response = await self.browse_raw(album_id)

        return self.details_parser.parse_album_page(response, album_id)

    async def lyrics_next_raw(self, video_id: str) -> dict:
        if not isinstance(video_id, str) or not VIDEO_ID_PATTERN.fullmatch(video_id):
            raise InvalidURLError("Invalid video ID")

        return await self.http.request(endpoint="next", payload={"videoId": video_id})

    async def lyrics_browse_raw(self, lyrics_id: str, *, timed: bool) -> dict:
        """`timed=True` sends as the Android client, required for synced lyrics."""

        profile = self.http.android_client if timed else None
        return await self.http.request(
            endpoint="browse", payload={"browseId": lyrics_id}, profile=profile
        )

    async def lyrics_continuation_raw(self, token: str) -> dict:
        """Fetch a pronunciation/translation continuation (Android client)."""

        return await self.http.request(
            endpoint="browse",
            payload={"continuation": unquote(token)},
            profile=self.http.android_client,
        )

    async def _fetch_extended_lyrics(self, token: str) -> list[str] | None:
        """Fetch one extended-lyrics track, returning `None` on any failure.

        Pronunciation/translation are optional extras, so a failure here
        must not discard the lyrics that were already fetched.
        """

        try:
            response = await self.lyrics_continuation_raw(token)
        except MusicSearchError:
            logger.debug("Extended lyrics request failed", exc_info=True)
            return None

        return self.lyrics_parser.parse_extended_lyrics(response)

    async def get_lyrics_id(self, video_id: str) -> str | None:
        """Look up a track's lyrics browse ID, or `None` if it has no lyrics."""

        response = await self.lyrics_next_raw(video_id)
        return self.lyrics_parser.extract_lyrics_id(response)

    async def get_lyrics(
        self,
        query: str,
        synced: bool = True,
        fallback: bool = True,
        lyrics_filter: LyricsFilter | list[LyricsFilter] | None = None,
    ) -> Lyrics | None:
        """Fetch a track's lyrics, or `None` if it has none.

        `query` may be a video ID or a YouTube/YouTube Music URL, same
        as `search()`. Synced (word-timed) lyrics are only available
        through YouTube Music's Android client and aren't offered for
        every track; when `fallback` is True (the default) and synced
        lyrics aren't available, this falls back to plain, untimed
        lyrics instead of returning `None`. Set `fallback=False` to get
        only synced lyrics or nothing.

        `lyrics_filter` requests extra lyrics variants alongside the
        original: `LyricsFilter.PRONUNCIATION`, `LyricsFilter.TRANSLATION`,
        or a list containing both. Must be `LyricsFilter` members; plain
        strings are rejected with `TypeError`. Only honored for synced
        lyrics, and only for tracks that actually offer them.
        """

        wanted = _normalize_lyrics_filter(lyrics_filter)

        video_id = self.extract_video_id(query)

        if not video_id:
            raise InvalidURLError("Expected a video ID or YouTube URL")

        lyrics_id = await self.get_lyrics_id(video_id)

        if not lyrics_id:
            return None

        lyrics = None

        if synced:
            response = await self.lyrics_browse_raw(lyrics_id, timed=True)
            lyrics = self.lyrics_parser.parse_timed_lyrics(response)

            if lyrics is not None and wanted:
                await self._attach_extended_lyrics(lyrics, response, wanted)

            if lyrics is None:
                lyrics = self.lyrics_parser.parse_plain_lyrics(response)

            if lyrics is not None and not lyrics.synced and not fallback:
                return None

        if lyrics is None and (not synced or fallback):
            response = await self.lyrics_browse_raw(lyrics_id, timed=False)
            lyrics = self.lyrics_parser.parse_plain_lyrics(response)

        if lyrics is None:
            return None

        lyrics.video_id = video_id
        lyrics.lyrics_id = lyrics_id

        return lyrics

    async def _attach_extended_lyrics(
        self,
        lyrics: Lyrics,
        response: dict,
        wanted: set[LyricsFilter],
    ) -> None:
        tokens = self.lyrics_parser.extract_extended_tokens(response)
        lyrics.translation_source = tokens.get("translation_source")

        names = [
            name.value
            for name in (LyricsFilter.PRONUNCIATION, LyricsFilter.TRANSLATION)
            if name in wanted and name.value in tokens
        ]

        if not names:
            return

        results = await asyncio.gather(
            *(self._fetch_extended_lyrics(tokens[name]) for name in names)
        )

        self.lyrics_parser.merge_extended_lyrics(lyrics, **dict(zip(names, results, strict=True)))

    async def close(self) -> None:
        await self.http.close()

    async def __aenter__(self) -> "YTMusic":
        await self.http.get_session()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()
