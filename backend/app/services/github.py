"""The two calls to GitHub that "Sign in with GitHub" needs."""

from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.services.errors import ServiceError

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
USER_URL = "https://api.github.com/user"
# read:user only lets us read the public profile; we never touch repositories.
SCOPE = "read:user"


class GitHubError(ServiceError):
    pass


@dataclass
class GitHubProfile:
    id: int
    login: str
    name: str | None
    avatar_url: str | None


def authorize_url(state: str) -> str:
    """Where to send the browser so the person can approve the sign-in.

    No redirect_uri: GitHub then uses the callback URL configured on the
    OAuth App, so it cannot be pointed anywhere else.
    """
    query = urlencode({"client_id": settings.github_client_id, "scope": SCOPE, "state": state})
    return f"{AUTHORIZE_URL}?{query}"


async def exchange_code(code: str) -> str:
    """Trade the one-time code from the callback for a GitHub access token."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                TOKEN_URL,
                data={
                    "client_id": settings.github_client_id,
                    "client_secret": settings.github_client_secret,
                    "code": code,
                },
                headers={"Accept": "application/json"},
            )
        data = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise GitHubError("Could not reach GitHub") from error

    token = data.get("access_token") if isinstance(data, dict) else None
    if not token:
        # GitHub answers 200 with an "error" field for a bad or reused code.
        raise GitHubError("GitHub did not accept the sign-in code")
    return token


async def fetch_profile(github_token: str) -> GitHubProfile:
    """Ask GitHub who the token belongs to. We use the token once and drop it."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                USER_URL,
                headers={
                    "Authorization": f"Bearer {github_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
        response.raise_for_status()
        data = response.json()
        return GitHubProfile(
            id=int(data["id"]),
            login=data["login"],
            name=data.get("name"),
            avatar_url=data.get("avatar_url"),
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
        raise GitHubError("Could not read the GitHub profile") from error
