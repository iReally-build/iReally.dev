"""Sign in with GitHub.

1. /auth/github/login sends the browser to GitHub.
2. GitHub sends it back to /auth/github/callback with a one-time code.
3. We swap the code for the person's GitHub profile, find or create our
   user, set the refresh cookie and send the browser to the website.
4. The website calls /auth/refresh to turn that cookie into an access token.
"""

import secrets
from typing import Annotated

from fastapi import APIRouter, Cookie, Response
from fastapi.responses import RedirectResponse

from app.config import settings
from app.routers.params import Session
from app.schemas.user import AccessToken
from app.services import github, tokens, users
from app.services.errors import BadRequestError, UnauthorizedError

router = APIRouter(prefix="/auth", tags=["auth"])

STATE_COOKIE = "oauth_state"
REFRESH_COOKIE = "refresh_token"
# Browsers send these cookies only to the auth routes, never with ordinary
# API calls, so they are exposed as little as possible.
COOKIE_PATH = "/api/v1/auth"
STATE_MAX_AGE = 600  # seconds to finish signing in on GitHub


def set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        path=COOKIE_PATH,
        httponly=True,  # invisible to JavaScript, so a script injection cannot steal it
        secure=settings.secure_cookies,
        samesite="lax",  # not sent on requests made by other websites
    )


def clear_cookie(response: Response, name: str) -> None:
    response.delete_cookie(
        name, path=COOKIE_PATH, httponly=True, secure=settings.secure_cookies, samesite="lax"
    )


@router.get("/github/login")
async def github_login() -> RedirectResponse:
    # `state` proves that the callback belongs to a sign-in this browser
    # started: GitHub echoes it back and we compare it with the cookie.
    # Without it, an attacker could trick someone into finishing the
    # attacker's sign-in and using the site as the attacker.
    state = secrets.token_urlsafe(32)
    response = RedirectResponse(github.authorize_url(state), status_code=302)
    set_cookie(response, STATE_COOKIE, state, STATE_MAX_AGE)
    return response


@router.get("/github/callback")
async def github_callback(
    session: Session,
    code: str | None = None,
    state: str | None = None,
    oauth_state: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    if not state or not oauth_state or not secrets.compare_digest(state, oauth_state):
        raise BadRequestError("Sign-in could not be verified. Please try again.")
    if not code:
        # The person pressed "Cancel" on GitHub.
        raise BadRequestError("Sign-in was cancelled.")

    github_token = await github.exchange_code(code)
    profile = await github.fetch_profile(github_token)
    user = await users.login_with_github(session, profile)
    await session.commit()

    response = RedirectResponse(settings.web_origin, status_code=302)
    clear_cookie(response, STATE_COOKIE)
    set_cookie(
        response,
        REFRESH_COOKIE,
        tokens.create_token(user.id, "refresh"),
        int(tokens.REFRESH_LIFETIME.total_seconds()),
    )
    return response


@router.post("/refresh", response_model=AccessToken)
async def refresh(session: Session, refresh_token: Annotated[str | None, Cookie()] = None):
    if not refresh_token:
        raise UnauthorizedError("Not signed in")
    user_id = tokens.read_token(refresh_token, "refresh")
    user = await users.get_user(session, user_id)  # 401 if the account is gone
    return {"access_token": tokens.create_token(user.id, "access")}


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    clear_cookie(response, REFRESH_COOKIE)
