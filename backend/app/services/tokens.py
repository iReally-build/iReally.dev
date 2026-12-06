"""Our own login tokens (JWTs), issued after GitHub confirms who someone is.

Two kinds, both signed with JWT_SECRET:
- access: short-lived, sent with every API call as "Authorization: Bearer".
  If one leaks it stops working within minutes.
- refresh: long-lived, kept in an HttpOnly cookie that JavaScript cannot
  read. Its only use is to get a new access token.
"""

from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt

from app.config import settings
from app.services.errors import UnauthorizedError

ALGORITHM = "HS256"
ACCESS_LIFETIME = timedelta(minutes=15)
REFRESH_LIFETIME = timedelta(days=30)

TokenType = Literal["access", "refresh"]


def create_token(user_id: int, token_type: TokenType, lifetime: timedelta | None = None) -> str:
    if lifetime is None:
        lifetime = ACCESS_LIFETIME if token_type == "access" else REFRESH_LIFETIME
    now = datetime.now(UTC)
    claims = {"sub": str(user_id), "type": token_type, "iat": now, "exp": now + lifetime}
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)


def read_token(token: str, expected_type: TokenType) -> int:
    """Check signature, expiry and type; return the user id."""
    try:
        # Naming the algorithm matters: it stops a forged token from choosing
        # a weaker one (or "none") for itself.
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp", "type"]},
        )
        # A refresh token must not work as an access token, or the other way round.
        if claims["type"] != expected_type:
            raise ValueError("wrong token type")
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as error:
        raise UnauthorizedError("Invalid or expired token") from error
