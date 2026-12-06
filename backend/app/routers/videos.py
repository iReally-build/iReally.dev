from fastapi import APIRouter, Request

from app.config import settings
from app.routers.params import CurrentUser, Cursor, Id, Limit, OptionalUser, Session
from app.schemas.common import Page
from app.schemas.video import LikeResult, VideoDetail, VideoOut, ViewResult
from app.services import likes, videos, views
from app.services.videos import VideoSort

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=Page[VideoOut])
async def list_videos(
    session: Session,
    user: OptionalUser,
    sort: VideoSort = "popular",
    cursor: Cursor = None,
    limit: Limit = 24,
):
    items, next_cursor = await videos.list_videos(session, sort=sort, cursor=cursor, limit=limit)
    await likes.mark_liked(session, user, items)
    return {"items": items, "next_cursor": next_cursor}


@router.get("/{video_id}", response_model=VideoDetail)
async def get_video(session: Session, user: OptionalUser, video_id: Id):
    video = await videos.get_video(session, video_id)
    await likes.mark_liked(session, user, [video])
    previous, following = await videos.get_neighbours(session, video)
    return {
        **VideoOut.model_validate(video).model_dump(),
        "previous_video": previous,
        "next_video": following,
    }


# PUT and DELETE rather than one POST "toggle": each says what the result
# should be, so repeating a request (double click, retry) is harmless.
@router.put("/{video_id}/like", response_model=LikeResult)
async def like_video(session: Session, user: CurrentUser, video_id: Id):
    like_count, liked = await likes.like_video(session, user.id, video_id)
    await session.commit()
    return {"like_count": like_count, "liked": liked}


@router.delete("/{video_id}/like", response_model=LikeResult)
async def unlike_video(session: Session, user: CurrentUser, video_id: Id):
    like_count, liked = await likes.unlike_video(session, user.id, video_id)
    await session.commit()
    return {"like_count": like_count, "liked": liked}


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
