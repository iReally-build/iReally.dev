"""Sign-in for the phone app: where it may be sent back to, and the
one-time codes it swaps for tokens (see models/login_code.py for why)."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import LoginCode
from app.services.errors import BadRequestError

# Long enough for the browser to hand the code to the app, and no longer.
CODE_LIFETIME = timedelta(seconds=60)


def is_allowed_redirect(redirect: str | None) -> bool:
    """Whether a sign-in may end at this app address.

    Only addresses that start with a prefix from MOBILE_REDIRECT_PREFIXES.
    Without this check, a crafted sign-in link could deliver someone's
    code to an address the attacker controls.
    """
    if not redirect:
        return False
    prefixes = [prefix.strip() for prefix in settings.mobile_redirect_prefixes.split(",")]
    return any(prefix and redirect.startswith(prefix) for prefix in prefixes)


def redirect_with(redirect: str, **params: str) -> str:
    """The app address with query parameters added."""
    separator = "&" if "?" in redirect else "?"
    return f"{redirect}{separator}{urlencode(params)}"


def _hash(code: str) -> str:
    # A plain hash is enough: the code is long and random, so it cannot
    # be guessed the way a password can.
    return hashlib.sha256(code.encode()).hexdigest()


async def create_code(session: AsyncSession, user_id: int) -> str:
    """Make a one-time code for this user. The caller commits."""
    now = datetime.now(UTC)
    # Tidy up: codes nobody collected would otherwise stay forever.
    await session.execute(delete(LoginCode).where(LoginCode.expires_at < now))
    code = secrets.token_urlsafe(32)
    session.add(LoginCode(code_hash=_hash(code), user_id=user_id, expires_at=now + CODE_LIFETIME))
    await session.flush()
    return code


async def redeem_code(session: AsyncSession, code: str) -> int:
    """Use up a code and return whose it was. The caller commits.

    Deleting and reading in one statement is what makes "once" true: of
    two requests with the same code, only one finds a row to delete.
    """
    user_id = await session.scalar(
        delete(LoginCode)
        .where(LoginCode.code_hash == _hash(code), LoginCode.expires_at > datetime.now(UTC))
        .returning(LoginCode.user_id)
    )
    if user_id is None:
        # Unknown, already used and expired all look the same on purpose.
        raise BadRequestError("This sign-in code is no longer valid. Please sign in again.")
    return user_id
