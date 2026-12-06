from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.channel import Channel


class Project(Base):
    __tablename__ = "projects"
    # Slugs only need to be unique inside one channel: /c/<channel>/<project>.
    __table_args__ = (UniqueConstraint("channel_id", "slug", name="uq_projects_channel_id_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"))
    slug: Mapped[str]
    name: Mapped[str]
    description: Mapped[str | None]
    url: Mapped[str | None]
    repo_url: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # lazy="raise": must be loaded by the query (see Video for why).
    channel: Mapped[Channel] = relationship(lazy="raise")
