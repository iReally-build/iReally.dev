from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.channel import Channel
from app.models.project import Project


class Video(Base):
    __tablename__ = "videos"
    __table_args__ = (
        # A channel cannot list the same YouTube video twice.
        UniqueConstraint("channel_id", "youtube_id", name="uq_videos_channel_id_youtube_id"),
        # One index per feed ordering, with id last as the tiebreak, so a page
        # is read straight from the index instead of sorting every video.
        Index("ix_videos_popular", "view_count", "published_at", "id"),
        Index("ix_videos_new", "published_at", "id"),
        Index("ix_videos_channel_new", "channel_id", "published_at", "id"),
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
    # Where the best moment starts, in seconds. NULL: the creator set none.
    highlight_start_seconds: Mapped[int | None]
    # Stored counters, updated in the same transaction as the like/view row,
    # so feeds never need COUNT queries.
    view_count: Mapped[int] = mapped_column(default=0, server_default="0")
    like_count: Mapped[int] = mapped_column(default=0, server_default="0")
    # When the video appeared on iReally (oEmbed does not expose YouTube's date).
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Not a database column: whether the user making the current request
    # likes this video. services/likes.py fills it in for signed-in users.
    liked_by_me = False

    # lazy="raise": async code cannot load these on first access, so a query
    # that forgets to load them fails loudly instead of at some later await.
    channel: Mapped[Channel] = relationship(lazy="raise")
    project: Mapped[Project | None] = relationship(lazy="raise")
