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
    published_at: datetime
    channel: ChannelSummary
    project: ProjectSummary | None
