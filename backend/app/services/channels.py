from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, User
from app.services.errors import ConflictError, NotFoundError

# Services add rows and flush, but never commit: the caller (CLI command or
# request) owns the transaction, so several steps succeed or fail together.


async def get_channel_by_slug(session: AsyncSession, slug: str) -> Channel:
    channel = await session.scalar(select(Channel).where(Channel.slug == slug))
    if channel is None:
        raise NotFoundError(f"No channel with slug '{slug}'")
    return channel


async def get_public_channel(session: AsyncSession, slug: str) -> Channel:
    """Like get_channel_by_slug, but unapproved channels do not exist publicly."""
    channel = await get_channel_by_slug(session, slug)
    if not channel.is_approved:
        raise NotFoundError(f"No channel with slug '{slug}'")
    return channel


async def create_channel(session: AsyncSession, *, username: str, slug: str, name: str) -> Channel:
    """Admin CLI: create an approved channel, and its owner if they do not exist yet."""
    await _ensure_slug_is_free(session, slug)
    user = await session.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(username=username)
        session.add(user)
        await session.flush()  # assigns user.id
    # Channels made by the admin CLI skip the approval queue.
    return await create_channel_for(session, user, slug=slug, name=name, is_approved=True)


async def create_channel_for(
    session: AsyncSession,
    owner: User,
    *,
    slug: str,
    name: str,
    bio: str | None = None,
    avatar_url: str | None = None,
    is_approved: bool = False,
) -> Channel:
    """Create a channel for an existing user. Unapproved unless told otherwise."""
    await _ensure_slug_is_free(session, slug)
    if await session.scalar(select(Channel).where(Channel.owner_id == owner.id)):
        raise ConflictError(f"User '{owner.username}' already has a channel (one per user)")

    channel = Channel(
        owner_id=owner.id,
        slug=slug,
        name=name,
        bio=bio,
        avatar_url=avatar_url,
        is_approved=is_approved,
    )
    session.add(channel)
    await session.flush()
    return channel


async def _ensure_slug_is_free(session: AsyncSession, slug: str) -> None:
    if await session.scalar(select(Channel).where(Channel.slug == slug)):
        raise ConflictError(f"Channel slug '{slug}' is already taken")
