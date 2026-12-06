from datetime import datetime

from app.schemas.common import OrmModel


class ChannelSummary(OrmModel):
    """The few channel fields shown next to a video or project."""

    slug: str
    name: str
    avatar_url: str | None


class ChannelOut(ChannelSummary):
    bio: str | None
    subscriber_count: int
    # Always false for requests that are not signed in.
    subscribed_by_me: bool
    created_at: datetime


class SubscriptionResult(OrmModel):
    subscriber_count: int
    subscribed: bool
