from fastapi import APIRouter

from app.routers.params import CurrentUser, Cursor, Limit, Session
from app.schemas.channel import ChannelSummary
from app.schemas.common import Page
from app.schemas.user import MeOut
from app.schemas.video import VideoOut
from app.services import likes, subscriptions, users, videos

router = APIRouter(tags=["me"])


@router.get("/me", response_model=MeOut)
async def get_me(session: Session, user: CurrentUser):
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "avatar_url": user.avatar_url,
        "is_admin": user.is_admin,
        "channel_slug": await users.get_channel_slug(session, user.id),
    }


@router.get("/me/feed", response_model=Page[VideoOut])
async def get_feed(session: Session, user: CurrentUser, cursor: Cursor = None, limit: Limit = 24):
    """New videos from the channels the user subscribes to."""
    items, next_cursor = await videos.list_videos(
        session, sort="new", cursor=cursor, limit=limit, subscriber_id=user.id
    )
    await likes.mark_liked(session, user, items)
    return {"items": items, "next_cursor": next_cursor}


@router.get("/me/subscriptions", response_model=list[ChannelSummary])
async def get_subscriptions(session: Session, user: CurrentUser):
    return await subscriptions.list_subscribed_channels(session, user.id)
