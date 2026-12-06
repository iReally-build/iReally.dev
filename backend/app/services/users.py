from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, User
from app.services.errors import NotFoundError, UnauthorizedError
from app.services.github import GitHubProfile


async def get_user(session: AsyncSession, user_id: int) -> User:
    """The user a valid token points at. Missing means the account was
    deleted after the token was issued, so treat it as not signed in."""
    user = await session.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Invalid or expired token")
    return user


async def get_channel_slug(session: AsyncSession, user_id: int) -> str | None:
    return await session.scalar(select(Channel.slug).where(Channel.owner_id == user_id))


async def login_with_github(session: AsyncSession, profile: GitHubProfile) -> User:
    """Find or create the user for a GitHub profile. The caller commits.

    Users are matched on GitHub's numeric id, which never changes, rather
    than on the username, which people can change.
    """
    user = await session.scalar(select(User).where(User.github_id == profile.id))

    if user is None:
        # A user created by the admin CLI has a username but no GitHub id
        # yet. Signing in with that GitHub username claims it (and its
        # channel) instead of creating a duplicate. GitHub usernames ignore
        # upper/lower case, so compare that way.
        user = await session.scalar(
            select(User).where(
                func.lower(User.username) == profile.login.lower(), User.github_id.is_(None)
            )
        )
        if user is not None:
            user.github_id = profile.id

    await _release_username(session, profile.login, keep=user)

    if user is None:
        user = User(github_id=profile.id, username=profile.login)
        session.add(user)

    # Refresh on every login, so a new avatar or name on GitHub shows up here.
    user.username = profile.login
    user.display_name = profile.name
    user.avatar_url = profile.avatar_url
    await session.flush()
    return user


async def _release_username(session: AsyncSession, username: str, keep: User | None) -> None:
    """Make sure nobody else holds this username.

    It can happen when someone renamed their GitHub account and another
    person took the old name. GitHub says the name is now this person's, so
    the previous holder gets a placeholder until their next login fixes it.
    """
    holder = await session.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if holder is not None and holder is not keep:
        holder.username = f"{holder.username}-{holder.id}"
        await session.flush()


async def set_admin(session: AsyncSession, username: str, is_admin: bool) -> User:
    """Grant or revoke admin rights (admin CLI only; there is no API for this)."""
    user = await session.scalar(select(User).where(func.lower(User.username) == username.lower()))
    if user is None:
        raise NotFoundError(f"No user with username '{username}' (they must sign in once first)")
    user.is_admin = is_admin
    await session.flush()
    return user
