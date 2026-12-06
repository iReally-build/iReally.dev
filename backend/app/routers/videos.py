from fastapi import APIRouter

from app.routers.params import Cursor, Id, Limit, Session
from app.schemas.common import Page
from app.schemas.video import VideoOut
from app.services import videos
from app.services.videos import VideoSort

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=Page[VideoOut])
async def list_videos(
    session: Session, sort: VideoSort = "popular", cursor: Cursor = None, limit: Limit = 24
):
    items, next_cursor = await videos.list_videos(session, sort=sort, cursor=cursor, limit=limit)
    return {"items": items, "next_cursor": next_cursor}


@router.get("/{video_id}", response_model=VideoOut)
async def get_video(session: Session, video_id: Id):
    return await videos.get_video(session, video_id)
