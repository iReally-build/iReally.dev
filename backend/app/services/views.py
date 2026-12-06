import hashlib
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Video, VideoView
from app.services.videos import get_video

# One viewer counts at most once per video in this window.
DEDUPE_WINDOW = timedelta(hours=24)


def make_viewer_hash(ip: str, user_agent: str) -> str:
    """Identify an anonymous viewer without storing their IP address.

    The salt is secret, so the hash cannot be reversed by trying every IP.
    """
    raw = f"{settings.view_hash_salt}|{ip}|{user_agent}"
    return hashlib.sha256(raw.encode()).hexdigest()


def user_viewer_id(user_id: int) -> str:
    """The viewer identity of a signed-in user. The "user:" prefix can never
    collide with an anonymous hash, which is 64 hex characters."""
    return f"user:{user_id}"


async def record_view(session: AsyncSession, video_id: int, viewer_hash: str) -> tuple[int, bool]:
    """Count a view unless this viewer already counted in the last 24 hours.

    Returns (current view_count, whether this call counted). The caller commits.
    """
    video = await get_video(session, video_id)  # 404 if missing or not public

    # Two requests from the same viewer can arrive together (double click,
    # two tabs). Without a lock both would see "no recent view" and both
    # would count. This lock makes the second wait until the first commits;
    # it is keyed on video + viewer, so other viewers are not held up, and
    # Postgres releases it automatically when the transaction ends.
    await session.execute(select(func.pg_advisory_xact_lock(_lock_key(video_id, viewer_hash))))

    already_counted = await session.scalar(
        select(VideoView.id)
        .where(
            VideoView.video_id == video_id,
            VideoView.viewer_hash == viewer_hash,
            VideoView.created_at > func.now() - DEDUPE_WINDOW,
        )
        .limit(1)
    )
    if already_counted:
        # Re-read the count: other viewers may have added views since `video` loaded.
        view_count = await session.scalar(select(Video.view_count).where(Video.id == video_id))
        return view_count, False

    session.add(VideoView(video_id=video_id, viewer_hash=viewer_hash))
    # Let the database do the +1. Reading the number in Python and writing
    # back number + 1 would lose views when two different viewers overlap.
    view_count = await session.scalar(
        update(Video)
        .where(Video.id == video.id)
        .values(view_count=Video.view_count + 1)
        .returning(Video.view_count)
    )
    return view_count, True


def _lock_key(video_id: int, viewer_hash: str) -> int:
    """Advisory locks are keyed by a 64-bit integer, so hash our pair into one."""
    digest = hashlib.sha256(f"{video_id}:{viewer_hash}".encode()).digest()
    return int.from_bytes(digest[:8], "big", signed=True)
