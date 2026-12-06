from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Subscription, User
from app.services.channels import get_public_channel

# The same pattern as services/likes.py: the database decides whether a row
# was really added or removed, and the stored counter moves only then.
# Both functions return (current subscriber_count, whether the user is now
# subscribed). The caller commits.


async def subscribe(session: AsyncSession, user_id: int, slug: str) -> tuple[int, bool]:
    """Subscribe to a channel. Subscribing again changes nothing."""
    channel = await get_public_channel(session, slug)  # 404 if missing or unapproved

    inserted = await session.scalar(
        insert(Subscription)
        .values(user_id=user_id, channel_id=channel.id)
        .on_conflict_do_nothing()
        .returning(Subscription.channel_id)
    )
    if inserted is None:
        return await _subscriber_count(session, channel.id), True

    subscriber_count = await session.scalar(
        update(Channel)
        .where(Channel.id == channel.id)
        .values(subscriber_count=Channel.subscriber_count + 1)
        .returning(Channel.subscriber_count)
    )
    return subscriber_count, True


async def unsubscribe(session: AsyncSession, user_id: int, slug: str) -> tuple[int, bool]:
    """Unsubscribe. Doing it without a subscription changes nothing."""
    channel = await get_public_channel(session, slug)

    deleted = await session.scalar(
        delete(Subscription)
        .where(Subscription.user_id == user_id, Subscription.channel_id == channel.id)
        .returning(Subscription.channel_id)
    )
    if deleted is None:
        return await _subscriber_count(session, channel.id), False

    subscriber_count = await session.scalar(
        update(Channel)
        .where(Channel.id == channel.id)
        .values(subscriber_count=func.greatest(Channel.subscriber_count - 1, 0))
        .returning(Channel.subscriber_count)
    )
    return subscriber_count, False


async def mark_subscribed(session: AsyncSession, user: User | None, channel: Channel) -> None:
    """Set subscribed_by_me on the channel for this user (False for visitors)."""
    subscribed = False
    if user is not None:
        subscribed = bool(
            await session.scalar(
                select(Subscription.channel_id).where(
                    Subscription.user_id == user.id, Subscription.channel_id == channel.id
                )
            )
        )
    channel.subscribed_by_me = subscribed


async def list_subscribed_channels(session: AsyncSession, user_id: int) -> list[Channel]:
    """The approved channels a user follows, by name."""
    query = (
        select(Channel)
        .join(Subscription, Subscription.channel_id == Channel.id)
        .where(Subscription.user_id == user_id, Channel.is_approved)
        .order_by(func.lower(Channel.name), Channel.id)
    )
    return list(await session.scalars(query))


async def _subscriber_count(session: AsyncSession, channel_id: int) -> int:
    return await session.scalar(select(Channel.subscriber_count).where(Channel.id == channel_id))
