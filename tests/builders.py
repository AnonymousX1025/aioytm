"""Small builders for fake InnerTube responses used by the browse/search tests."""

import asyncio

from aioytm import YTMusic


def run(coro):
    return asyncio.run(coro)


def make_client(handler):
    """A client whose HTTP layer calls `handler(endpoint, payload, params)`.

    Returns `(client, calls)`; every request is recorded in `calls`.
    """

    yt = YTMusic(use_visitor=False)
    calls = []

    async def request(endpoint, payload=None, params=None, profile=None, context_extra=None):
        calls.append(
            {
                "endpoint": endpoint,
                "payload": payload or {},
                "params": params or {},
                "context_extra": context_extra,
            }
        )
        return handler(endpoint, payload or {}, params or {})

    yt.http.request = request

    return yt, calls


# ---------------- generic pieces ----------------


def text(*parts):
    return {"runs": [{"text": part} for part in parts]}


def page_config(kind):
    return {
        "browseEndpointContextSupportedConfigs": {
            "browseEndpointContextMusicConfig": {"pageType": kind}
        }
    }


def link(label, browse_id, kind=None):
    endpoint = {"browseId": browse_id, **(page_config(kind) if kind else {})}
    return {"text": label, "navigationEndpoint": {"browseEndpoint": endpoint}}


def artist_link(name, browse_id):
    return link(name, browse_id, "MUSIC_PAGE_TYPE_ARTIST")


def column(*runs):
    runs = [{"text": run} if isinstance(run, str) else run for run in runs]
    return {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": runs}}}


def thumbnails():
    return {
        "musicThumbnailRenderer": {
            "thumbnail": {
                "thumbnails": [
                    {
                        "url": "https://lh3.googleusercontent.com/x=w60-h60",
                        "width": 60,
                        "height": 60,
                    }
                ]
            }
        }
    }


def explicit_badge():
    return {
        "badges": [{"musicInlineBadgeRenderer": {"icon": {"iconType": "MUSIC_EXPLICIT_BADGE"}}}]
    }


def play_overlay(playlist_id):
    return {
        "musicItemThumbnailOverlayRenderer": {
            "content": {
                "musicPlayButtonRenderer": {
                    "playNavigationEndpoint": {"watchPlaylistEndpoint": {"playlistId": playlist_id}}
                }
            }
        }
    }


# ---------------- search results ----------------


def list_item(title, browse_id, kind, meta_runs, **extra):
    renderer = {
        "thumbnail": thumbnails(),
        "flexColumns": [column(title), column(*meta_runs)],
        "navigationEndpoint": {"browseEndpoint": {"browseId": browse_id, **page_config(kind)}},
        **extra,
    }
    return {"musicResponsiveListItemRenderer": renderer}


def search_response(items, continuation=None):
    response = {"contents": {"tabbedSearchResultsRenderer": {"shelf": {"contents": items}}}}

    if continuation:
        response["contents"]["tabbedSearchResultsRenderer"]["shelf"]["continuations"] = [
            {"nextContinuationData": {"continuation": continuation}}
        ]

    return response


# ---------------- pages ----------------


def two_row(title, browse_id, subtitle_runs, playlist_id=None):
    renderer = {
        "title": text(title),
        "subtitle": {"runs": subtitle_runs},
        "navigationEndpoint": {"browseEndpoint": {"browseId": browse_id}},
        "thumbnailRenderer": thumbnails(),
    }

    if playlist_id:
        renderer["thumbnailOverlay"] = play_overlay(playlist_id)

    return {"musicTwoRowItemRenderer": renderer}


def carousel(title, items, more=None):
    header = {"title": text(title)}

    if more:
        header["moreContentButton"] = {
            "buttonRenderer": {
                "navigationEndpoint": {
                    "clickTrackingParams": "CT",
                    "browseEndpoint": {"browseId": more[0], "params": more[1]},
                }
            }
        }

    return {
        "musicCarouselShelfRenderer": {
            "header": {"musicCarouselShelfBasicHeaderRenderer": header},
            "contents": items,
        }
    }


def track_row(
    index,
    title="Song",
    artists=(("Artist", "UCartist"),),
    duration="3:30",
    video_id=True,
    set_id=None,
):
    artist_runs = []

    for name, browse_id in artists:
        if artist_runs:
            artist_runs.append({"text": ", "})

        artist_runs.append(artist_link(name, browse_id) if browse_id else {"text": name})

    renderer = {
        "flexColumns": [column(f"{title} {index}"), column(*artist_runs)],
        "fixedColumns": [
            {"musicResponsiveListItemFixedColumnRenderer": {"text": {"simpleText": duration}}}
        ],
        "index": {"runs": [{"text": str(index)}]},
    }

    if video_id:
        renderer["playlistItemData"] = {
            "videoId": f"video{index:05d}",
            **({"playlistSetVideoId": set_id} if set_id else {}),
        }

    return {"musicResponsiveListItemRenderer": renderer}
