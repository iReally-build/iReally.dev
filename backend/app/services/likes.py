from collections.abc import Iterable

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Like, User, Video
from app.services.videos import get_video

# Both functions return (current like_count, whether the user now likes the
# video). The caller commits.


async def like_video(session: AsyncSession, user_id: int, video_id: int) -> tuple[int, bool]:
    """Like a video. Liking it again changes nothing."""
    await get_video(session, video_id)  # 404 if missing or not public

    # ON CONFLICT DO NOTHING makes the database decide whether this is a new
    # like. If the same user sends two requests at once, the second waits for
    # the first and then inserts nothing, so the count below moves only once.
    inserted = await session.scalar(
        insert(Like)
        .values(user_id=user_id, video_id=video_id)
        .on_conflict_do_nothing()
        .returning(Like.video_id)
    )
    if inserted is None:
        return await _like_count(session, video_id), True

    # Let the database do the +1 (see services/views.py for why).
    like_count = await session.scalar(
        update(Video)
        .where(Video.id == video_id)
        .values(like_count=Video.like_count + 1)
        .returning(Video.like_count)
    )
    return like_count, True


async def unlike_video(session: AsyncSession, user_id: int, video_id: int) -> tuple[int, bool]:
    """Remove a like. Unliking something that was not liked changes nothing."""
    await get_video(session, video_id)

    deleted = await session.scalar(
        delete(Like)
        .where(Like.user_id == user_id, Like.video_id == video_id)
        .returning(Like.video_id)
    )
    if deleted is None:
        return await _like_count(session, video_id), False

    # greatest(..., 0): the counter can never show a negative number, even if
    # it was ever out of step with the likes table.
    like_count = await session.scalar(
        update(Video)
        .where(Video.id == video_id)
        .values(like_count=func.greatest(Video.like_count - 1, 0))
        .returning(Video.like_count)
    )
    return like_count, False


async def mark_liked(session: AsyncSession, user: User | None, videos: Iterable[Video]) -> None:
    """Set liked_by_me on each video for this user.

    One query for the whole list, instead of one per video.
    """
    videos = list(videos)
    liked_ids: set[int] = set()
    if user is not None and videos:
        liked_ids = set(
            await session.scalars(
                select(Like.video_id).where(
                    Like.user_id == user.id, Like.video_id.in_([video.id for video in videos])
                )
            )
        )
    # Always assign, also for anonymous requests: a video object that is
    # reused within a session must not keep an earlier user's answer.
    for video in videos:
        video.liked_by_me = video.id in liked_ids


async def _like_count(session: AsyncSession, video_id: int) -> int:
    return await session.scalar(select(Video.like_count).where(Video.id == video_id))
