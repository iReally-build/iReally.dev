"""Admin routes. Every one needs a signed-in admin: 401 when signed out,
403 for everyone else (see AdminUser)."""

from fastapi import APIRouter

from app.routers.params import AdminUser, Cursor, Id, Limit, Session
from app.schemas.admin import AdminActionOut, AdminChannelDetail, AdminChannelOut
from app.schemas.common import Page
from app.services import admin
from app.services.admin import ChannelStatus

router = APIRouter(prefix="/admin", tags=["admin"])

# Channels are addressed by id, not slug: the slug of an unapproved channel
# is not public.


@router.get("/channels", response_model=Page[AdminChannelOut])
async def list_channels(
    session: Session,
    user: AdminUser,
    status: ChannelStatus = "pending",
    cursor: Cursor = None,
    limit: Limit = 24,
):
    items, next_cursor = await admin.list_channels(
        session, status=status, cursor=cursor, limit=limit
    )
    return {"items": items, "next_cursor": next_cursor}


@router.get("/channels/{channel_id}", response_model=AdminChannelDetail)
async def get_channel(session: Session, user: AdminUser, channel_id: Id):
    return await admin.get_channel_detail(session, channel_id)


@router.post("/channels/{channel_id}/approve", response_model=AdminChannelDetail)
async def approve_channel(session: Session, user: AdminUser, channel_id: Id):
    await admin.set_channel_approval(session, user, channel_id, approved=True)
    await session.commit()
    return await admin.get_channel_detail(session, channel_id)


@router.post("/channels/{channel_id}/unapprove", response_model=AdminChannelDetail)
async def unapprove_channel(session: Session, user: AdminUser, channel_id: Id):
    await admin.set_channel_approval(session, user, channel_id, approved=False)
    await session.commit()
    return await admin.get_channel_detail(session, channel_id)


@router.delete("/channels/{channel_id}", status_code=204)
async def delete_channel(session: Session, user: AdminUser, channel_id: Id) -> None:
    await admin.delete_channel(session, user, channel_id)
    await session.commit()


@router.delete("/videos/{video_id}", status_code=204)
async def delete_video(session: Session, user: AdminUser, video_id: Id) -> None:
    await admin.delete_video(session, user, video_id)
    await session.commit()


@router.get("/actions", response_model=Page[AdminActionOut])
async def list_actions(session: Session, user: AdminUser, cursor: Cursor = None, limit: Limit = 24):
    items, next_cursor = await admin.list_actions(session, cursor=cursor, limit=limit)
    return {"items": items, "next_cursor": next_cursor}
