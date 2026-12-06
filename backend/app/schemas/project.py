from datetime import datetime

from app.schemas.channel import ChannelSummary
from app.schemas.common import OrmModel
from app.schemas.video import VideoOut


class ProjectOut(OrmModel):
    slug: str
    name: str
    description: str | None
    url: str | None
    repo_url: str | None
    created_at: datetime
    channel: ChannelSummary


class ProjectWithVideos(OrmModel):
    project: ProjectOut
    videos: list[VideoOut]
