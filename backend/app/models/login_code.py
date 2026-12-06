from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LoginCode(Base):
    """A one-time code that the phone app swaps for its tokens.

    After GitHub sign-in the browser can only hand the app an address, and
    addresses end up in logs and histories. So the address carries this
    short-lived code instead of the tokens themselves.
    """

    __tablename__ = "login_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Only a hash is stored, like a password: a copy of this table is not
    # enough to sign in as someone.
    code_hash: Mapped[str] = mapped_column(unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
