from fastapi import APIRouter

from app.routers.params import CurrentUser, Cursor, Limit, OptionalUser, Session
from app.schemas.channel import ChannelOut, SubscriptionResult
from app.schemas.common import Page
from app.schemas.project import ProjectWithVideos
from app.schemas.video import VideoOut
from app.services import channels, likes, projects, subscriptions, videos

router = APIRouter(prefix="/channels", tags=["channels"])


@router.get("/{slug}", response_model=ChannelOut)
async def get_channel(session: Session, user: OptionalUser, slug: str):
    channel = await channels.get_public_channel(session, slug)
    await subscriptions.mark_subscribed(session, user, channel)
    return channel


@router.put("/{slug}/subscription", response_model=SubscriptionResult)
async def subscribe(session: Session, user: CurrentUser, slug: str):
    subscriber_count, subscribed = await subscriptions.subscribe(session, user.id, slug)
    await session.commit()
    return {"subscriber_count": subscriber_count, "subscribed": subscribed}


@router.delete("/{slug}/subscription", response_model=SubscriptionResult)
async def unsubscribe(session: Session, user: CurrentUser, slug: str):
    subscriber_count, subscribed = await subscriptions.unsubscribe(session, user.id, slug)
    await session.commit()
    return {"subscriber_count": subscriber_count, "subscribed": subscribed}


@router.get("/{slug}/videos", response_model=Page[VideoOut])
async def list_channel_videos(
    session: Session, user: OptionalUser, slug: str, cursor: Cursor = None, limit: Limit = 24
):
    channel = await channels.get_public_channel(session, slug)
    items, next_cursor = await videos.list_videos(
        session, sort="new", cursor=cursor, limit=limit, channel_id=channel.id
    )
    await likes.mark_liked(session, user, items)
    return {"items": items, "next_cursor": next_cursor}


@router.get("/{slug}/projects/{project_slug}", response_model=ProjectWithVideos)
async def get_project(session: Session, user: OptionalUser, slug: str, project_slug: str):
    project = await projects.get_public_project(session, slug, project_slug)
    project_videos = await videos.list_project_videos(session, project.id)
    await likes.mark_liked(session, user, project_videos)
    return {"project": project, "videos": project_videos}
