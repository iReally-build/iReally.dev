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
    # Seconds into the video where its best moment starts, if the creator set one.
    highlight_start_seconds: int | None
    view_count: int
    like_count: int
    # Always false for requests that are not signed in.
    liked_by_me: bool
    published_at: datetime
    channel: ChannelSummary
    project: ProjectSummary | None


class EpisodeLink(OrmModel):
    """Just enough of a neighbouring video to link to it."""

    id: int
    title: str
    episode_number: int | None
    thumbnail_url: str | None


class VideoDetail(VideoOut):
    """One video, plus its neighbours in the project's watching order.

    Only the single-video route returns this; lists use VideoOut so they
    need no extra queries.
    """

    previous_video: EpisodeLink | None
    next_video: EpisodeLink | None


class ViewResult(OrmModel):
    view_count: int
    # False when this viewer already counted in the last 24 hours.
    counted: bool


class LikeResult(OrmModel):
    like_count: int
    liked: bool
