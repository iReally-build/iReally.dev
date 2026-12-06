from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Video(Base):
    __tablename__ = "videos"
    # A channel cannot list the same YouTube video twice.
    __table_args__ = (
        UniqueConstraint("channel_id", "youtube_id", name="uq_videos_channel_id_youtube_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"))
    # Deleting a project keeps its videos; they just lose the link.
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), index=True
    )
    youtube_id: Mapped[str]
    title: Mapped[str]
    description: Mapped[str | None]
    thumbnail_url: Mapped[str | None]
    episode_number: Mapped[int | None]
    # Stored counters, updated in the same transaction as the like/view row,
    # so feeds never need COUNT queries.
    view_count: Mapped[int] = mapped_column(default=0, server_default="0")
    like_count: Mapped[int] = mapped_column(default=0, server_default="0")
    # When the video appeared on iReally (oEmbed does not expose YouTube's date).
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
