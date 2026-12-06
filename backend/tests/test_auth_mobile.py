from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import func, select, update

from app.models import LoginCode, User
from app.services import login_codes, tokens

APP = "ireally://auth"
LOGIN = "/api/v1/auth/github/login"
CALLBACK = "/api/v1/auth/github/callback"
TOKEN = "/api/v1/auth/mobile/token"
REFRESH = "/api/v1/auth/mobile/refresh"


async def start(client, redirect=APP) -> str:
    """Start a phone sign-in; return the state GitHub would echo back."""
    login = await client.get(LOGIN, params={"client": "mobile", "redirect": redirect})
    assert login.status_code == 302, login.text
    return parse_qs(urlparse(login.headers["location"]).query)["state"][0]


async def sign_in(client, redirect=APP) -> str:
    """The whole browser part; return the one-time code handed to the app."""
    state = await start(client, redirect)
    callback = await client.get(CALLBACK, params={"code": "good-code", "state": state})
    assert callback.status_code == 302, callback.text
    location = callback.headers["location"]
    assert location.startswith(redirect)
    return parse_qs(urlparse(location).query)["code"][0]


async def count(session, model) -> int:
    return await session.scalar(select(func.count()).select_from(model))


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# --- the whole flow ----------------------------------------------------------


async def test_phone_sign_in_from_start_to_me(client, session, github_says):
    code = await sign_in(client)

    response = await client.post(TOKEN, json={"code": code})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "refresh_token", "token_type"}
    me = await client.get("/api/v1/me", headers=bearer(body["access_token"]))
    assert me.json()["username"] == "dane"

    refreshed = await client.post(REFRESH, json={"refresh_token": body["refresh_token"]})
    assert refreshed.status_code == 200
    assert set(refreshed.json()) == {"access_token", "token_type"}
    again = await client.get("/api/v1/me", headers=bearer(refreshed.json()["access_token"]))
    assert again.status_code == 200
    assert await count(session, LoginCode) == 0  # used up


async def test_tokens_never_appear_in_an_address_and_no_cookie_is_set(client, github_says):
    state = await start(client)
    callback = await client.get(CALLBACK, params={"code": "good-code", "state": state})

    query = parse_qs(urlparse(callback.headers["location"]).query)
    assert set(query) == {"code"}
    # The code is not a token: it cannot be used as one.
    assert (await client.get("/api/v1/me", headers=bearer(query["code"][0]))).status_code == 401
    # The phone's browser is not signed in to the website...
    assert "refresh_token" not in client.cookies
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401
    # ...and the helper cookies are gone.
    assert "oauth_state" not in client.cookies and "oauth_redirect" not in client.cookies


async def test_the_database_stores_only_a_hash_of_the_code(client, session, github_says):
    code = await sign_in(client)

    stored = await session.scalar(select(LoginCode))

    assert stored.code_hash != code and code not in stored.code_hash
    assert len(code) >= 40
    assert timedelta(0) < stored.expires_at - datetime.now(UTC) <= timedelta(seconds=60)


async def test_expo_go_address_works_when_allowed(client, github_says, monkeypatch):
    monkeypatch.setattr("app.config.settings.mobile_redirect_prefixes", "ireally://, exp://")
    redirect = "exp://192.168.1.20:8081/--/auth"

    code = await sign_in(client, redirect)

    assert (await client.post(TOKEN, json={"code": code})).status_code == 200


async def test_redirect_that_already_has_a_query_gets_an_ampersand(client, github_says):
    state = await start(client, "ireally://auth?from=watch")
    callback = await client.get(CALLBACK, params={"code": "good-code", "state": state})

    location = callback.headers["location"]
    assert location.startswith("ireally://auth?from=watch&code=")


# --- one-time codes ----------------------------------------------------------


async def test_a_code_works_only_once(client, github_says):
    code = await sign_in(client)

    first = await client.post(TOKEN, json={"code": code})
    second = await client.post(TOKEN, json={"code": code})

    assert first.status_code == 200
    assert second.status_code == 400
    assert "no longer valid" in second.json()["detail"]


async def test_an_expired_code_is_refused(client, session, github_says):
    code = await sign_in(client)
    await session.execute(
        update(LoginCode).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )

    response = await client.post(TOKEN, json={"code": code})

    assert response.status_code == 400
    assert (
        response.json()["detail"] == (await client.post(TOKEN, json={"code": "x"})).json()["detail"]
    )


@pytest.mark.parametrize("body", [{"code": "never-issued"}, {"code": ""}, {}, {"code": "a" * 500}])
async def test_unknown_or_malformed_codes_are_refused(client, github_says, body):
    await sign_in(client)  # a real code exists, but this is not it

    response = await client.post(TOKEN, json=body)

    assert response.status_code in (400, 422)
    assert "access_token" not in response.text


async def test_creating_a_code_removes_expired_ones(session):
    user = User(username="dane")
    session.add(user)
    await session.flush()
    await login_codes.create_code(session, user.id)
    await session.execute(
        update(LoginCode).values(expires_at=datetime.now(UTC) - timedelta(minutes=5))
    )

    fresh = await login_codes.create_code(session, user.id)

    assert await count(session, LoginCode) == 1
    assert await login_codes.redeem_code(session, fresh) == user.id


# --- where a sign-in may end -------------------------------------------------


@pytest.mark.parametrize(
    "redirect",
    [
        "https://evil.example/steal",
        "exp://192.168.1.20:8081/--/auth",  # not allowed unless configured
        "evil://auth",
        "xireally://auth",
        "javascript:alert(1)",
        "",
        None,
    ],
)
async def test_redirects_outside_the_allow_list_are_refused(client, redirect):
    params = {"client": "mobile"} | ({"redirect": redirect} if redirect is not None else {})

    response = await client.get(LOGIN, params=params)

    assert response.status_code == 400
    assert "location" not in response.headers
    assert "oauth_redirect" not in client.cookies


async def test_empty_prefix_in_the_setting_allows_nothing_extra(monkeypatch):
    monkeypatch.setattr("app.config.settings.mobile_redirect_prefixes", "ireally://,, ")

    assert login_codes.is_allowed_redirect("ireally://auth")
    assert not login_codes.is_allowed_redirect("https://evil.example")
    assert not login_codes.is_allowed_redirect(" ")


async def test_a_tampered_redirect_cookie_falls_back_to_the_website(client, github_says):
    state = await start(client)
    client.cookies.set("oauth_redirect", "https://evil.example/steal", path="/api/v1/auth")

    callback = await client.get(CALLBACK, params={"code": "good-code", "state": state})

    assert "evil.example" not in callback.headers["location"]
    assert "code=" not in callback.headers["location"]


async def test_unknown_client_kind_is_rejected(client):
    assert (await client.get(LOGIN, params={"client": "desktop"})).status_code == 422


async def test_cancelling_on_github_returns_to_the_app_with_an_error(client, session, github_says):
    state = await start(client)

    callback = await client.get(CALLBACK, params={"state": state})

    assert callback.headers["location"] == "ireally://auth?error=cancelled"
    assert await count(session, LoginCode) == 0


async def test_bad_state_gives_the_app_nothing(client, session, github_says):
    await start(client)

    callback = await client.get(CALLBACK, params={"code": "good-code", "state": "forged"})

    assert callback.status_code == 400
    assert await count(session, LoginCode) == 0 and await count(session, User) == 0


# --- refresh -----------------------------------------------------------------


async def mobile_tokens(client) -> dict:
    return (await client.post(TOKEN, json={"code": await sign_in(client)})).json()


async def test_refresh_refuses_bad_tokens(client, session, github_says):
    issued = await mobile_tokens(client)
    user = await session.scalar(select(User))
    expired = tokens.create_token(user.id, "refresh", lifetime=timedelta(seconds=-1))

    for bad in (expired, "not-a-token", issued["access_token"], issued["refresh_token"] + "x"):
        response = await client.post(REFRESH, json={"refresh_token": bad})
        assert response.status_code == 401, bad
    for malformed in ({}, {"refresh_token": ""}, {"refresh_token": None}):
        assert (await client.post(REFRESH, json=malformed)).status_code == 422


async def test_refresh_for_a_deleted_account_is_401(client, session, github_says):
    issued = await mobile_tokens(client)
    await session.delete(await session.scalar(select(User)))
    await session.flush()

    response = await client.post(REFRESH, json={"refresh_token": issued["refresh_token"]})

    assert response.status_code == 401


async def test_logout_is_204(client):
    assert (await client.post("/api/v1/auth/mobile/logout")).status_code == 204


# --- the two worlds stay apart -----------------------------------------------


async def test_mobile_refresh_ignores_the_website_cookie(client, github_says):
    # Sign in the website way: the browser now holds the refresh cookie.
    login = await client.get(LOGIN)
    state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    await client.get(CALLBACK, params={"code": "good-code", "state": state})
    assert "refresh_token" in client.cookies

    assert (await client.post(REFRESH)).status_code == 422
    assert (await client.post(REFRESH, json={})).status_code == 422


async def test_website_refresh_ignores_a_token_in_the_body(client, github_says):
    issued = await mobile_tokens(client)

    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": issued["refresh_token"]}
    )

    assert response.status_code == 401


async def test_website_sign_in_after_an_abandoned_phone_sign_in_stays_on_the_website(
    client, github_says
):
    await start(client)  # opened GitHub for the app, then gave up
    assert "oauth_redirect" in client.cookies

    login = await client.get(LOGIN)
    state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    callback = await client.get(CALLBACK, params={"code": "good-code", "state": state})

    assert "oauth_redirect" not in client.cookies
    assert not callback.headers["location"].startswith("ireally://")
    assert "refresh_token" in client.cookies
