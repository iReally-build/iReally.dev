"""Sign in with GitHub.

The website:
1. /auth/github/login sends the browser to GitHub.
2. GitHub sends it back to /auth/github/callback with a one-time code.
3. We swap the code for the person's GitHub profile, find or create our
   user, set the refresh cookie and send the browser to the website.
4. The website calls /auth/refresh to turn that cookie into an access token.

The phone app has no cookie jar of its own and is not a web address, so:
1. It opens /auth/github/login?client=mobile&redirect=<app address> in the
   phone's browser. Steps 1 and 2 above happen there.
3. Instead of setting a cookie, we send the browser to the app address
   with a one-time code of our own.
4. The app swaps that code for tokens at /auth/mobile/token and keeps the
   refresh token itself. /auth/mobile/refresh takes it in the request body.
The two never mix: cookie routes ignore request bodies, and the mobile
routes ignore cookies.
"""

import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, Response
from fastapi.responses import RedirectResponse

from app.config import settings
from app.routers.params import Session
from app.schemas.user import AccessToken, LoginCodeIn, MobileTokens, RefreshIn
from app.services import github, login_codes, tokens, users
from app.services.errors import BadRequestError, UnauthorizedError

router = APIRouter(prefix="/auth", tags=["auth"])

STATE_COOKIE = "oauth_state"
REFRESH_COOKIE = "refresh_token"
# Set only during a phone sign-in: the app address to return to.
REDIRECT_COOKIE = "oauth_redirect"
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
async def github_login(
    client: Literal["web", "mobile"] = "web", redirect: str | None = None
) -> RedirectResponse:
    if client == "mobile" and not login_codes.is_allowed_redirect(redirect):
        raise BadRequestError("This app address is not allowed for sign-in.")

    # `state` proves that the callback belongs to a sign-in this browser
    # started: GitHub echoes it back and we compare it with the cookie.
    # Without it, an attacker could trick someone into finishing the
    # attacker's sign-in and using the site as the attacker.
    state = secrets.token_urlsafe(32)
    response = RedirectResponse(github.authorize_url(state), status_code=302)
    set_cookie(response, STATE_COOKIE, state, STATE_MAX_AGE)
    if client == "mobile" and redirect:
        # Remember across the trip to GitHub that this sign-in ends in the app.
        set_cookie(response, REDIRECT_COOKIE, redirect, STATE_MAX_AGE)
    else:
        # A phone sign-in that was started but never finished must not
        # turn this website sign-in into one.
        clear_cookie(response, REDIRECT_COOKIE)
    return response


@router.get("/github/callback")
async def github_callback(
    session: Session,
    code: str | None = None,
    state: str | None = None,
    oauth_state: Annotated[str | None, Cookie()] = None,
    oauth_redirect: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    if not state or not oauth_state or not secrets.compare_digest(state, oauth_state):
        raise BadRequestError("Sign-in could not be verified. Please try again.")
    # Checked again: a cookie comes from the browser, so it could have
    # been changed since we set it.
    app_redirect = oauth_redirect if login_codes.is_allowed_redirect(oauth_redirect) else None

    if not code:
        # The person pressed "Cancel" on GitHub.
        if app_redirect:
            return _finish(login_codes.redirect_with(app_redirect, error="cancelled"))
        raise BadRequestError("Sign-in was cancelled.")

    github_token = await github.exchange_code(code)
    profile = await github.fetch_profile(github_token)
    user = await users.login_with_github(session, profile)

    if app_redirect:
        # The phone app: hand over a one-time code, never the tokens. No
        # cookie is set, so the phone's browser is not signed in.
        login_code = await login_codes.create_code(session, user.id)
        await session.commit()
        return _finish(login_codes.redirect_with(app_redirect, code=login_code))

    await session.commit()
    response = _finish(settings.web_origin)
    set_cookie(
        response,
        REFRESH_COOKIE,
        tokens.create_token(user.id, "refresh"),
        int(tokens.REFRESH_LIFETIME.total_seconds()),
    )
    return response


def _finish(location: str) -> RedirectResponse:
    """Leave the sign-in: go to `location` and drop the helper cookies."""
    response = RedirectResponse(location, status_code=302)
    clear_cookie(response, STATE_COOKIE)
    clear_cookie(response, REDIRECT_COOKIE)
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


# --- The phone app ---------------------------------------------------------------


@router.post("/mobile/token", response_model=MobileTokens)
async def mobile_token(session: Session, body: LoginCodeIn):
    """Swap the one-time code from the sign-in redirect for tokens."""
    user_id = await login_codes.redeem_code(session, body.code)
    await session.commit()
    return {
        "access_token": tokens.create_token(user_id, "access"),
        "refresh_token": tokens.create_token(user_id, "refresh"),
    }


@router.post("/mobile/refresh", response_model=AccessToken)
async def mobile_refresh(session: Session, body: RefreshIn):
    user_id = tokens.read_token(body.refresh_token, "refresh")
    user = await users.get_user(session, user_id)  # 401 if the account is gone
    return {"access_token": tokens.create_token(user.id, "access")}


@router.post("/mobile/logout", status_code=204)
async def mobile_logout() -> None:
    """Nothing to do on the server: tokens are not stored here, so the app
    signs out by deleting its own copy. The route exists so the app has
    one place to call if that ever changes."""
