from datetime import datetime

from app.schemas.channel import ChannelSummary
from app.schemas.common import OrmModel


class ProjectSummary(OrmModel):
    slug: str
    name: str


class VideoOut(OrmModel):
    id: int
    youtube_id: str
    title: str
    description: str | None
    thumbnail_url: str | None
    episode_number: int | None
    view_count: int
    like_count: int
    # Always false for requests that are not signed in.
    liked_by_me: bool
    published_at: datetime
    channel: ChannelSummary
    project: ProjectSummary | None


class ViewResult(OrmModel):
    view_count: int
    # False when this viewer already counted in the last 24 hours.
    counted: bool


class LikeResult(OrmModel):
    like_count: int
    liked: bool
