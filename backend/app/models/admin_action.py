from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class AdminAction(Base):
    """One line of the audit log: which admin did what, to what, and when."""

    __tablename__ = "admin_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    # SET NULL: the log outlives the admin's account.
    admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    action: Mapped[str]  # for example "approve_channel"
    target_type: Mapped[str]  # "channel" or "video"
    # A plain number, not a foreign key: the target may have been deleted,
    # and that is exactly when the log matters most.
    target_id: Mapped[int]
    # What the target was called at the time, so the line still makes sense
    # after the target is gone.
    description: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
