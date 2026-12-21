BASE_URL = "https://music.youtube.com"
API_URL = f"{BASE_URL}/youtubei/v1"

DEFAULT_LANGUAGE = "en"
DEFAULT_COUNTRY = "US"

DEFAULT_TIMEOUT = 20
DEFAULT_RETRIES = 2
DEFAULT_VISITOR_TTL = 86400
DEFAULT_MAX_PAGES = 10

SONG_FILTER = "EgWKAQIIAWoSEAQQAxAFEAoQCRAVEA4QEBAR"
ARTIST_FILTER = "EgWKAQIgAWoSEAUQCRADEAQQChAQEA4QFRAR"
ALBUM_FILTER = "EgWKAQIYAWoSEAkQAxAFEAQQChAQEBUQDhAR"
PLAYLIST_FILTERS = {
    "featured": "EgeKAQQoADgBahIQDhAFEAMQBBAJEAoQFRAREBA%3D",
    "community": "EgeKAQQoAEABahIQDhAFEAMQBBAJEAoQFRAREBA%3D",
}

VIDEO_ID_LENGTH = 11

WEB_API_KEY = "AIzaSyC9XL3ZjWddXya6X74dJoCTL-WEYFDNX30"
ANDROID_API_KEY = "AIzaSyAOghZGza2MQSZkY_zfZ370N-PUdXEo8AI"

# Sent with the visitor-ID lookup only. In the EU, music.youtube.com
# otherwise redirects to consent.youtube.com and the page has no visitor ID.
# "CAI" records that non-essential cookies were rejected.
CONSENT_COOKIE = "SOCS=CAI"

# How long a failed visitor-ID lookup is remembered before trying again.
DEFAULT_VISITOR_RETRY_DELAY = 300

# A 429 asking us to wait longer than this is raised instead of slept through.
MAX_RETRY_AFTER = 30
