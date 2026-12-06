from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

import httpx

from app.services.errors import ServiceError

OEMBED_URL = "https://www.youtube.com/oembed"
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
# Path prefixes that are followed directly by the video ID.
ID_PATH_PREFIXES = ("embed", "shorts", "live", "v")


class YouTubeError(ServiceError):
    pass


@dataclass
class VideoMetadata:
    title: str
    thumbnail_url: str | None


def extract_video_id(url: str) -> str:
    """Return the video ID from the common YouTube URL forms.

    Handles watch?v=ID, youtu.be/ID, /embed/ID and /shorts/ID.
    """
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    parts = [part for part in parsed.path.split("/") if part]

    video_id = None
    if host == "youtu.be" and parts:
        video_id = parts[0]
    elif host in YOUTUBE_HOSTS:
        if parts == ["watch"]:
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in ID_PATH_PREFIXES:
            video_id = parts[1]

    if not video_id or not _looks_like_video_id(video_id):
        raise YouTubeError(f"Not a recognised YouTube video URL: {url}")
    return video_id


def _looks_like_video_id(value: str) -> bool:
    # YouTube IDs are 11 characters from the URL-safe base64 alphabet.
    return len(value) == 11 and all(c.isascii() and (c.isalnum() or c in "-_") for c in value)


async def fetch_metadata(youtube_id: str) -> VideoMetadata:
    """Look up title and thumbnail through YouTube oEmbed (no API key needed)."""
    params = {"url": f"https://www.youtube.com/watch?v={youtube_id}", "format": "json"}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(OEMBED_URL, params=params)
    except httpx.HTTPError as error:
        raise YouTubeError(f"Could not reach YouTube: {error}") from error

    if response.status_code != 200:
        # oEmbed answers 4xx for videos that are private, removed, or mistyped.
        raise YouTubeError(
            f"YouTube has no public or unlisted video '{youtube_id}' "
            f"(oEmbed status {response.status_code})"
        )
    data = response.json()
    return VideoMetadata(title=data["title"], thumbnail_url=data.get("thumbnail_url"))
