from typing import Annotated

from fastapi import Depends, Path, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.services import tokens, users
from app.services.errors import ForbiddenError, UnauthorizedError

# Shared parameter types, so every list route pages the same way.
Session = Annotated[AsyncSession, Depends(get_session)]
Cursor = Annotated[str | None, Query(description="next_cursor from the previous page")]
Limit = Annotated[int, Query(ge=1, le=50)]
# Ids are 32-bit integers in Postgres; anything outside that range cannot
# exist, so reject it here (422) instead of letting the query fail (500).
Id = Annotated[int, Path(ge=1, le=2**31 - 1)]

# Reads "Authorization: Bearer <token>". auto_error=False lets us decide what
# a missing header means: an error for some routes, "anonymous" for others.
bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


async def get_optional_user(session: Session, credentials: Credentials) -> User | None:
    """The signed-in user, or None for an anonymous request.

    A token that is present but invalid or expired is still a 401, so the
    web app notices, refreshes its token and retries instead of silently
    acting as an anonymous visitor.
    """
    if credentials is None:
        return None
    user_id = tokens.read_token(credentials.credentials, "access")
    return await users.get_user(session, user_id)


async def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise UnauthorizedError("Not signed in")
    return user


# Use these as parameter types in routes: `user: CurrentUser`.
CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]


async def get_admin_user(user: CurrentUser) -> User:
    """401 when signed out (from CurrentUser), 403 when signed in but not an admin."""
    if not user.is_admin:
        raise ForbiddenError("Admins only")
    return user


AdminUser = Annotated[User, Depends(get_admin_user)]
