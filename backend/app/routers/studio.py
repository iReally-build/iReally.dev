"""The Studio: a creator managing their own channel, projects and videos.

Every route needs a signed-in user and works only on that user's channel.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.models import Channel
from app.routers.params import CurrentUser, Cursor, Id, Limit, Session
from app.schemas.common import Page
from app.schemas.studio import (
    ChannelCreate,
    ChannelUpdate,
    MyChannelOut,
    MyProjectOut,
    MyVideoOut,
    ProjectCreate,
    ProjectUpdate,
    VideoCreate,
    VideoUpdate,
)
from app.services import studio

router = APIRouter(prefix="/me", tags=["studio"])


async def get_my_channel(session: Session, user: CurrentUser) -> Channel:
    return await studio.get_my_channel(session, user.id)


# Routes that take `channel: MyChannel` answer 401 when signed out and 404
# when the user has no channel yet, before their own code runs.
MyChannel = Annotated[Channel, Depends(get_my_channel)]


# --- channel -----------------------------------------------------------------


@router.get("/channel", response_model=MyChannelOut)
async def read_channel(channel: MyChannel):
    return channel


@router.post("/channel", response_model=MyChannelOut, status_code=201)
async def create_channel(session: Session, user: CurrentUser, body: ChannelCreate):
    channel = await studio.create_my_channel(session, user, body.model_dump())
    await session.commit()
    return channel


@router.patch("/channel", response_model=MyChannelOut)
async def update_channel(session: Session, channel: MyChannel, body: ChannelUpdate):
    channel = await studio.update_my_channel(session, channel, body.changes())
    await session.commit()
    return channel


# --- projects ----------------------------------------------------------------


@router.get("/projects", response_model=list[MyProjectOut])
async def list_projects(session: Session, channel: MyChannel):
    return await studio.list_my_projects(session, channel)


@router.post("/projects", response_model=MyProjectOut, status_code=201)
async def create_project(session: Session, channel: MyChannel, body: ProjectCreate):
    project = await studio.create_my_project(session, channel, body.model_dump())
    await session.commit()
    return project


@router.patch("/projects/{slug}", response_model=MyProjectOut)
async def update_project(session: Session, channel: MyChannel, slug: str, body: ProjectUpdate):
    project = await studio.update_my_project(session, channel, slug, body.changes())
    await session.commit()
    return project


@router.delete("/projects/{slug}", status_code=204)
async def delete_project(session: Session, channel: MyChannel, slug: str) -> None:
    await studio.delete_my_project(session, channel, slug)
    await session.commit()


# --- videos ------------------------------------------------------------------


@router.get("/videos", response_model=Page[MyVideoOut])
async def list_videos(
    session: Session, channel: MyChannel, cursor: Cursor = None, limit: Limit = 24
):
    items, next_cursor = await studio.list_my_videos(session, channel, cursor=cursor, limit=limit)
    return {"items": items, "next_cursor": next_cursor}


@router.post("/videos", response_model=MyVideoOut, status_code=201)
async def add_video(session: Session, channel: MyChannel, body: VideoCreate):
    video = await studio.add_my_video(session, channel, **body.model_dump())
    await session.commit()
    return video


@router.patch("/videos/{video_id}", response_model=MyVideoOut)
async def update_video(session: Session, channel: MyChannel, video_id: Id, body: VideoUpdate):
    video = await studio.update_my_video(session, channel, video_id, body.changes())
    await session.commit()
    return video


@router.delete("/videos/{video_id}", status_code=204)
async def delete_video(session: Session, channel: MyChannel, video_id: Id) -> None:
    await studio.delete_my_video(session, channel, video_id)
    await session.commit()
