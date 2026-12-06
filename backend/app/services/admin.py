"""What admins can do: review, approve and remove.

Every change is written to the audit log (admin_actions) by the same
function that makes it, in the same transaction, so there is no change
without a log line and no log line without a change. The caller commits.
"""

from datetime import datetime
from typing import Literal

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import AdminAction, Channel, Project, User, Video
from app.services.cursors import decode_cursor, encode_cursor
from app.services.errors import NotFoundError

ChannelStatus = Literal["pending", "approved", "all"]


async def _page(
    session: AsyncSession,
    query: Select,
    model: type,
    *,
    newest_first: bool,
    cursor: str | None,
    limit: int,
) -> tuple[list, str | None]:
    """Keyset pagination on (created_at, id), as in services/videos.py.

    The query's first column must be `model`; rows are returned whole.
    """
    key = tuple_(model.created_at, model.id)
    if cursor:
        last = tuple_(*decode_cursor(cursor, [datetime, int]))
        query = query.where(key < last if newest_first else key > last)
    order = (
        (model.created_at.desc(), model.id.desc()) if newest_first else (model.created_at, model.id)
    )

    rows = list(await session.execute(query.order_by(*order).limit(limit + 1)))
    if len(rows) <= limit:
        return rows, None
    rows = rows[:limit]
    last_row = rows[-1][0]
    return rows, encode_cursor([last_row.created_at, last_row.id])


# --- reading -----------------------------------------------------------------


def _channels_with_details() -> Select:
    """Channel + owner's username + number of videos."""
    video_count = (
        select(func.count())
        .select_from(Video)
        .where(Video.channel_id == Channel.id)
        .correlate(Channel)
        .scalar_subquery()
    )
    return select(Channel, User.username, video_count).join(User, User.id == Channel.owner_id)


def _channel_dict(channel: Channel, owner_username: str, video_count: int) -> dict:
    return {
        "id": channel.id,
        "slug": channel.slug,
        "name": channel.name,
        "bio": channel.bio,
        "avatar_url": channel.avatar_url,
        "is_approved": channel.is_approved,
        "subscriber_count": channel.subscriber_count,
        "created_at": channel.created_at,
        "owner_username": owner_username,
        "video_count": video_count,
    }


async def list_channels(
    session: AsyncSession, *, status: ChannelStatus, cursor: str | None, limit: int
) -> tuple[list[dict], str | None]:
    query = _channels_with_details()
    if status != "all":
        query = query.where(Channel.is_approved == (status == "approved"))
    # The pending queue is oldest first, so whoever waited longest is
    # reviewed first. The other lists are newest first.
    rows, next_cursor = await _page(
        session, query, Channel, newest_first=status != "pending", cursor=cursor, limit=limit
    )
    return [_channel_dict(*row) for row in rows], next_cursor


async def get_channel_detail(session: AsyncSession, channel_id: int) -> dict:
    """A channel with all its projects and videos, approved or not."""
    row = (await session.execute(_channels_with_details().where(Channel.id == channel_id))).first()
    if row is None:
        raise NotFoundError(f"No channel with id {channel_id}")
    projects = await session.scalars(
        select(Project).where(Project.channel_id == channel_id).order_by(Project.created_at)
    )
    videos = await session.scalars(
        select(Video)
        .where(Video.channel_id == channel_id)
        .options(joinedload(Video.project))
        .order_by(Video.published_at.desc(), Video.id.desc())
    )
    return {"channel": _channel_dict(*row), "projects": list(projects), "videos": list(videos)}


async def list_actions(
    session: AsyncSession, *, cursor: str | None, limit: int
) -> tuple[list[dict], str | None]:
    """The audit log, newest first."""
    # Outer join: keep log lines whose admin account has been deleted.
    query = select(AdminAction, User.username).outerjoin(User, User.id == AdminAction.admin_id)
    rows, next_cursor = await _page(
        session, query, AdminAction, newest_first=True, cursor=cursor, limit=limit
    )
    items = [
        {
            "id": action.id,
            "admin_username": username,
            "action": action.action,
            "target_type": action.target_type,
            "target_id": action.target_id,
            "description": action.description,
            "created_at": action.created_at,
        }
        for action, username in rows
    ]
    return items, next_cursor


# --- changing ----------------------------------------------------------------


def _log(
    session: AsyncSession,
    admin: User,
    action: str,
    target_type: str,
    target_id: int,
    description: str,
) -> None:
    session.add(
        AdminAction(
            admin_id=admin.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            description=description,
        )
    )


async def _get_channel(session: AsyncSession, channel_id: int) -> Channel:
    channel = await session.get(Channel, channel_id)
    if channel is None:
        raise NotFoundError(f"No channel with id {channel_id}")
    return channel


async def set_channel_approval(
    session: AsyncSession, admin: User, channel_id: int, approved: bool
) -> None:
    """Approve (show publicly) or unapprove (hide again, deleting nothing)."""
    channel = await _get_channel(session, channel_id)
    if channel.is_approved == approved:
        return  # already so: nothing to change, nothing to log
    channel.is_approved = approved
    action = "approve_channel" if approved else "unapprove_channel"
    _log(session, admin, action, "channel", channel.id, channel.slug)
    await session.flush()


async def delete_channel(session: AsyncSession, admin: User, channel_id: int) -> None:
    """Remove a channel and everything in it. The owner's account stays."""
    channel = await _get_channel(session, channel_id)
    _log(session, admin, "delete_channel", "channel", channel.id, channel.slug)
    # The database removes the rest (ON DELETE CASCADE): projects, videos,
    # subscriptions, and through the videos their likes and views.
    await session.delete(channel)
    await session.flush()


async def delete_video(session: AsyncSession, admin: User, video_id: int) -> None:
    """Remove one video from any channel, with its likes and views."""
    video = await session.get(Video, video_id)
    if video is None:
        raise NotFoundError(f"No video with id {video_id}")
    _log(session, admin, "delete_video", "video", video.id, video.title)
    await session.delete(video)
    await session.flush()
