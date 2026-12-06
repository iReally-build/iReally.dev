from fastapi import APIRouter

from app.routers.params import Cursor, Limit, Session
from app.schemas.channel import ChannelOut
from app.schemas.common import Page
from app.schemas.project import ProjectWithVideos
from app.schemas.video import VideoOut
from app.services import channels, projects, videos

router = APIRouter(prefix="/channels", tags=["channels"])


@router.get("/{slug}", response_model=ChannelOut)
async def get_channel(session: Session, slug: str):
    return await channels.get_public_channel(session, slug)


@router.get("/{slug}/videos", response_model=Page[VideoOut])
async def list_channel_videos(
    session: Session, slug: str, cursor: Cursor = None, limit: Limit = 24
):
    channel = await channels.get_public_channel(session, slug)
    items, next_cursor = await videos.list_videos(
        session, sort="new", cursor=cursor, limit=limit, channel_id=channel.id
    )
    return {"items": items, "next_cursor": next_cursor}


@router.get("/{slug}/projects/{project_slug}", response_model=ProjectWithVideos)
async def get_project(session: Session, slug: str, project_slug: str):
    project = await projects.get_public_project(session, slug, project_slug)
    return {"project": project, "videos": await videos.list_project_videos(session, project.id)}
