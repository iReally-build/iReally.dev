from fastapi import APIRouter, Request

from app.config import settings
from app.routers.params import Cursor, Id, Limit, OptionalUser, Session
from app.schemas.common import Page
from app.schemas.video import VideoOut, ViewResult
from app.services import videos, views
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


@router.post("/{video_id}/view", response_model=ViewResult)
async def record_view(session: Session, request: Request, user: OptionalUser, video_id: Id):
    if user:
        # A signed-in viewer is one viewer on every device and network.
        viewer_hash = views.user_viewer_id(user.id)
    else:
        viewer_hash = views.make_viewer_hash(
            client_ip(request), request.headers.get("user-agent", "")
        )
    view_count, counted = await views.record_view(session, video_id, viewer_hash)
    # Services never commit; this request owns the transaction.
    await session.commit()
    return {"view_count": view_count, "counted": counted}


def client_ip(request: Request) -> str:
    """The visitor's IP address.

    Behind our reverse proxy the connection comes from the proxy, and the
    real visitor is the first address in X-Forwarded-For. The header is only
    believed when TRUSTED_PROXY is on, because any client can send it.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if settings.trusted_proxy and forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""
