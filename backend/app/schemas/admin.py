from datetime import datetime

from app.schemas.common import OrmModel
from app.schemas.studio import MyProjectOut, MyVideoOut


class AdminChannelOut(OrmModel):
    id: int
    slug: str
    name: str
    bio: str | None
    avatar_url: str | None
    is_approved: bool
    subscriber_count: int
    created_at: datetime
    owner_username: str
    video_count: int


class AdminChannelDetail(OrmModel):
    """Everything an admin needs to review a channel before approving it."""

    channel: AdminChannelOut
    projects: list[MyProjectOut]
    videos: list[MyVideoOut]


class AdminActionOut(OrmModel):
    id: int
    # None if the admin's account no longer exists.
    admin_username: str | None
    action: str
    target_type: str
    target_id: int
    description: str
    created_at: datetime
