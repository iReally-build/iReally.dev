# Importing every model here registers its table on Base.metadata, which is
# what Alembic's autogenerate compares against the database.
from app.models.admin_action import AdminAction
from app.models.base import Base
from app.models.channel import Channel
from app.models.like import Like
from app.models.login_code import LoginCode
from app.models.project import Project
from app.models.subscription import Subscription
from app.models.user import User
from app.models.video import Video
from app.models.video_view import VideoView

__all__ = [
    "AdminAction",
    "Base",
    "Channel",
    "Like",
    "LoginCode",
    "Project",
    "Subscription",
    "User",
    "Video",
    "VideoView",
]
