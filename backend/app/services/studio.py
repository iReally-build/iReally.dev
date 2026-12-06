"""What a creator can do to their own channel, projects and videos.

Every function starts from the caller's own channel, so there is no way to
name someone else's project or video: looking one up inside "my channel"
simply finds nothing, which the API reports as 404.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import Channel, Project, User, Video
from app.services import channels, projects, videos
from app.services.errors import NotFoundError


def _apply(row: object, changes: dict) -> None:
    """Copy the fields a PATCH request sent onto a database row."""
    for field, value in changes.items():
        setattr(row, field, value)


# --- channel -----------------------------------------------------------------


async def get_my_channel(session: AsyncSession, user_id: int) -> Channel:
    channel = await session.scalar(select(Channel).where(Channel.owner_id == user_id))
    if channel is None:
        raise NotFoundError("You do not have a channel yet")
    return channel


async def create_my_channel(session: AsyncSession, owner: User, fields: dict) -> Channel:
    # Not approved: it stays hidden from the public until an admin approves it.
    return await channels.create_channel_for(session, owner, is_approved=False, **fields)


async def update_my_channel(session: AsyncSession, channel: Channel, changes: dict) -> Channel:
    _apply(channel, changes)
    await session.flush()
    return channel


# --- projects ----------------------------------------------------------------


async def list_my_projects(session: AsyncSession, channel: Channel) -> list[Project]:
    query = select(Project).where(Project.channel_id == channel.id).order_by(Project.created_at)
    return list(await session.scalars(query))


async def create_my_project(session: AsyncSession, channel: Channel, fields: dict) -> Project:
    return await projects.create_project(session, channel_slug=channel.slug, **fields)


async def update_my_project(
    session: AsyncSession, channel: Channel, slug: str, changes: dict
) -> Project:
    project = await projects.get_project_by_slug(session, channel.id, slug)
    _apply(project, changes)
    await session.flush()
    return project


async def delete_my_project(session: AsyncSession, channel: Channel, slug: str) -> None:
    project = await projects.get_project_by_slug(session, channel.id, slug)
    # The foreign key is ON DELETE SET NULL: the project's videos stay and
    # just lose their project link.
    await session.delete(project)
    await session.flush()


# --- videos ------------------------------------------------------------------


def _my_videos(channel: Channel):
    """The owner's view: every video of the channel, approved or not."""
    return select(Video).where(Video.channel_id == channel.id).options(joinedload(Video.project))


async def list_my_videos(
    session: AsyncSession, channel: Channel, *, cursor: str | None, limit: int
) -> tuple[list[Video], str | None]:
    return await videos.list_videos(
        session, sort="new", cursor=cursor, limit=limit, base=_my_videos(channel)
    )


async def get_my_video(session: AsyncSession, channel: Channel, video_id: int) -> Video:
    # populate_existing: reload from the database even if this session
    # already holds the video, so video.project is always loaded and current.
    video = await session.scalar(
        _my_videos(channel).where(Video.id == video_id).execution_options(populate_existing=True)
    )
    if video is None:
        raise NotFoundError(f"No video with id {video_id}")
    return video


async def add_my_video(
    session: AsyncSession,
    channel: Channel,
    *,
    url: str,
    project_slug: str | None,
    episode_number: int | None,
    description: str | None,
    highlight_start_seconds: int | None,
) -> Video:
    video = await videos.add_video(
        session,
        channel_slug=channel.slug,
        url=url,
        project_slug=project_slug,
        episode_number=episode_number,
        highlight_start_seconds=highlight_start_seconds,
    )
    video.description = description
    await session.flush()
    return await get_my_video(session, channel, video.id)


async def update_my_video(
    session: AsyncSession, channel: Channel, video_id: int, changes: dict
) -> Video:
    video = await get_my_video(session, channel, video_id)
    if "project_slug" in changes:
        # The request names the project by slug; the row stores its id.
        project_slug = changes.pop("project_slug")
        if project_slug is None:
            video.project_id = None
        else:
            project = await projects.get_project_by_slug(session, channel.id, project_slug)
            video.project_id = project.id
    _apply(video, changes)
    await session.flush()
    return await get_my_video(session, channel, video.id)


async def delete_my_video(session: AsyncSession, channel: Channel, video_id: int) -> None:
    video = await get_my_video(session, channel, video_id)
    # Its likes and views go with it (ON DELETE CASCADE).
    await session.delete(video)
    await session.flush()
