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
    created_at: datetime
