from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class VideoView(Base):
    __tablename__ = "video_views"
    # Serves the dedupe question asked on every play: "has this viewer
    # watched this video in the last 24 hours?"
    __table_args__ = (Index("ix_video_views_dedupe", "video_id", "viewer_hash", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    # The user id, or a salted hash of IP + user agent for anonymous viewers.
    viewer_hash: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
