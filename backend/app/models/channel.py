from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    # "One channel per user" is enforced in the service, not here, so the
    # rule can be relaxed later without a migration.
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    bio: Mapped[str | None]
    avatar_url: Mapped[str | None]
    is_approved: Mapped[bool] = mapped_column(default=False, server_default="false")
    subscriber_count: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Not a database column: whether the user making the current request
    # subscribes to this channel. services/subscriptions.py fills it in.
    subscribed_by_me = False
