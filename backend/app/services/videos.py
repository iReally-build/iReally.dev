from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Video
from app.services import youtube
from app.services.channels import get_channel_by_slug
from app.services.errors import ConflictError
from app.services.projects import get_project_by_slug


async def add_video(
    session: AsyncSession,
    *,
    channel_slug: str,
    url: str,
    project_slug: str | None = None,
    episode_number: int | None = None,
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
    )
    session.add(video)
    await session.flush()
    return video
