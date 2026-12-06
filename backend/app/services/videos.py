from datetime import datetime
from typing import Literal

from sqlalchemy import Row, Select, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, joinedload

from app.models import Channel, Subscription, Video
from app.services import youtube
from app.services.channels import get_channel_by_slug
from app.services.cursors import decode_cursor, encode_cursor
from app.services.errors import ConflictError, NotFoundError
from app.services.projects import get_project_by_slug

VideoSort = Literal["popular", "new"]

# For each sort: the columns to order by (all descending) and the Python type
# of each, used to validate cursors. id is always last so the order is total.
SORTS = {
    "popular": ([Video.view_count, Video.published_at, Video.id], [int, datetime, int]),
    "new": ([Video.published_at, Video.id], [datetime, int]),
}

# Watching order inside a project: by episode number, videos without one
# last, then oldest first. The project page and the previous / next links
# on the watch page must agree, so both use this. id last makes it total.
PROJECT_ORDER = (Video.episode_number.asc().nulls_last(), Video.published_at, Video.id)


def public_videos() -> Select[tuple[Video]]:
    """Videos visible to the public, with channel and project loaded.

    Every public read starts here, so the "approved channels only" rule
    lives in one place.
    """
    return (
        select(Video)
        .join(Video.channel)
        .where(Channel.is_approved)
        # contains_eager reuses the join above to fill video.channel.
        .options(contains_eager(Video.channel), joinedload(Video.project))
    )


async def list_videos(
    session: AsyncSession,
    *,
    sort: VideoSort = "popular",
    cursor: str | None = None,
    limit: int = 24,
    channel_id: int | None = None,
    subscriber_id: int | None = None,
    base: Select[tuple[Video]] | None = None,
) -> tuple[list[Video], str | None]:
    """Return one page of public videos and the cursor for the next page.

    channel_id limits the list to one channel; subscriber_id limits it to
    the channels that user subscribes to (their feed). base replaces the
    "public videos only" starting point; the Studio uses it to list an
    owner's videos even while their channel is unapproved.
    """
    columns, types = SORTS[sort]
    if base is None:
        base = public_videos()
    query = base.order_by(*(column.desc() for column in columns))
    if channel_id is not None:
        query = query.where(Video.channel_id == channel_id)
    if subscriber_id is not None:
        subscribed_channels = select(Subscription.channel_id).where(
            Subscription.user_id == subscriber_id
        )
        query = query.where(Video.channel_id.in_(subscribed_channels))
    if cursor:
        # Row comparison: (a, b, id) < (x, y, z) means "sorts after the last
        # row of the previous page" when everything is descending.
        query = query.where(tuple_(*columns) < tuple_(*decode_cursor(cursor, types)))

    # Ask for one extra row to learn whether another page exists.
    videos = list(await session.scalars(query.limit(limit + 1)))
    if len(videos) <= limit:
        return videos, None
    videos = videos[:limit]
    last = videos[-1]
    return videos, encode_cursor([getattr(last, column.key) for column in columns])


async def get_video(session: AsyncSession, video_id: int) -> Video:
    video = await session.scalar(public_videos().where(Video.id == video_id))
    if video is None:
        raise NotFoundError(f"No video with id {video_id}")
    return video


async def list_project_videos(session: AsyncSession, project_id: int) -> list[Video]:
    """A project's videos in watching order: by episode, then by date."""
    query = public_videos().where(Video.project_id == project_id).order_by(*PROJECT_ORDER)
    return list(await session.scalars(query))


async def get_neighbours(session: AsyncSession, video: Video) -> tuple[Row | None, Row | None]:
    """The videos just before and just after this one in its project.

    Each is a row of (id, title, episode_number, thumbnail_url), or None at
    either end of the project and for a video that has no project.
    """
    if video.project_id is None:
        return None, None
    # Projects are short (a series of episodes), so read the whole ordered
    # list and look left and right. Only the four small columns are loaded.
    rows = (
        await session.execute(
            select(Video.id, Video.title, Video.episode_number, Video.thumbnail_url)
            .where(Video.project_id == video.project_id, Video.channel_id == video.channel_id)
            .order_by(*PROJECT_ORDER)
        )
    ).all()
    position = next(index for index, row in enumerate(rows) if row.id == video.id)
    previous = rows[position - 1] if position > 0 else None
    following = rows[position + 1] if position + 1 < len(rows) else None
    return previous, following


async def add_video(
    session: AsyncSession,
    *,
    channel_slug: str,
    url: str,
    project_slug: str | None = None,
    episode_number: int | None = None,
    highlight_start_seconds: int | None = None,
) -> Video:
    """Add a video by YouTube URL; title and thumbnail come from oEmbed."""
    channel = await get_channel_by_slug(session, channel_slug)
    project = None
    if project_slug:
        project = await get_project_by_slug(session, channel.id, project_slug)

    youtube_id = youtube.extract_video_id(url)
    existing = await session.scalar(
        select(Video).where(Video.channel_id == channel.id, Video.youtube_id == youtube_id)
    )
    if existing:
        raise ConflictError(f"Channel '{channel_slug}' already has video '{youtube_id}'")

    # Only call YouTube once we know the video is new.
    metadata = await youtube.fetch_metadata(youtube_id)
    video = Video(
        channel_id=channel.id,
        project_id=project.id if project else None,
        youtube_id=youtube_id,
        title=metadata.title,
        thumbnail_url=metadata.thumbnail_url,
        episode_number=episode_number,
        highlight_start_seconds=highlight_start_seconds,
    )
    session.add(video)
    await session.flush()
    return video
