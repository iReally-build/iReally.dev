"""Page metadata: the title, description and image a link should show
when it is shared (LinkedIn, Slack, ...) or listed by a search engine.

The website is a single-page app, so link-preview crawlers, which do not
run JavaScript, would see the same empty page for every address. This
module answers "what is at this path?" on the server instead.
"""

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Video
from app.services import channels, projects, videos
from app.services.errors import NotFoundError

SITE_NAME = "iReally.dev"
TAGLINE = (
    "A home for build-in-public developers: channels, projects, "
    "and the long-form videos behind them."
)
# Link previews cut descriptions off at about this length anyway.
MAX_DESCRIPTION = 200
# What slugs can look like (see schemas/studio.py). Anything else cannot be
# a real page, so it is never sent to the database.
SLUG = re.compile(r"[a-z0-9-]{1,100}")
MAX_ID = 2**31 - 1  # ids are 32-bit integers in Postgres


@dataclass
class PageMeta:
    title: str
    description: str
    image: str
    # The page's one official address. None for pages that do not exist.
    url: str | None
    type: str = "website"  # the Open Graph type
    # False asks search engines not to list the page.
    index: bool = True


def public_url(path: str) -> str:
    """The full public address of a path on the website."""
    return settings.web_origin.rstrip("/") + path


def default_image() -> str:
    return public_url("/og-image.png")


def _shorten(text: str | None) -> str | None:
    """One line of at most MAX_DESCRIPTION characters, or None if empty."""
    text = " ".join((text or "").split())
    if len(text) > MAX_DESCRIPTION:
        text = text[: MAX_DESCRIPTION - 1].rstrip() + "…"
    return text or None


def _default_meta() -> PageMeta:
    """For any address that is not a public page: site defaults, not indexed."""
    return PageMeta(
        title=SITE_NAME, description=TAGLINE, image=default_image(), url=None, index=False
    )


async def get_page_meta(session: AsyncSession, path: str) -> PageMeta:
    """Metadata for a website path such as "/watch/3" or "/c/crewone2".

    Never raises for a strange path: unknown, unapproved and malformed
    addresses all get the site defaults with index=False.
    """
    parts = [part for part in path.split("/") if part]
    try:
        match parts:
            case []:
                return PageMeta(
                    title=SITE_NAME, description=TAGLINE, image=default_image(), url=public_url("/")
                )
            case ["watch", video_id] if _is_id(video_id):
                return await _video_meta(session, int(video_id))
            case ["c", slug] if SLUG.fullmatch(slug):
                return await _channel_meta(session, slug)
            case ["c", slug, project_slug] if SLUG.fullmatch(slug) and SLUG.fullmatch(project_slug):
                return await _project_meta(session, slug, project_slug)
    except NotFoundError:
        pass
    return _default_meta()


def _is_id(text: str) -> bool:
    # isascii: str.isdigit() also accepts digits from other scripts.
    return text.isascii() and text.isdigit() and len(text) <= 10 and 1 <= int(text) <= MAX_ID


async def _video_meta(session: AsyncSession, video_id: int) -> PageMeta:
    video = await videos.get_video(session, video_id)
    return PageMeta(
        title=video.title,
        description=_shorten(video.description) or f"{video.channel.name} on {SITE_NAME}",
        image=video.thumbnail_url or default_image(),
        url=public_url(f"/watch/{video.id}"),
        type="video.other",
    )


async def _channel_meta(session: AsyncSession, slug: str) -> PageMeta:
    channel = await channels.get_public_channel(session, slug)
    return PageMeta(
        title=channel.name,
        description=_shorten(channel.bio) or f"{channel.name} on {SITE_NAME}",
        image=channel.avatar_url or default_image(),
        url=public_url(f"/c/{channel.slug}"),
    )


async def _project_meta(session: AsyncSession, slug: str, project_slug: str) -> PageMeta:
    project = await projects.get_public_project(session, slug, project_slug)
    newest_thumbnail = await session.scalar(
        select(Video.thumbnail_url)
        .where(Video.project_id == project.id, Video.thumbnail_url.is_not(None))
        .order_by(Video.published_at.desc(), Video.id.desc())
        .limit(1)
    )
    return PageMeta(
        title=project.name,
        description=_shorten(project.description)
        or f"A project by {project.channel.name} on {SITE_NAME}",
        image=newest_thumbnail or default_image(),
        url=public_url(f"/c/{project.channel.slug}/{project.slug}"),
    )
