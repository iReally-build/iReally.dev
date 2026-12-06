from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import func, select

from app.config import settings
from app.models import Channel, User, Video, VideoView
from app.services import github, tokens
from app.services.channels import create_channel

DANE = github.GitHubProfile(id=1001, login="dane", name="Dane", avatar_url="https://a.test/d.png")


@pytest.fixture
def github_says(monkeypatch):
    """Replace the two GitHub calls; return a function that sets the profile."""
    current = {"profile": DANE}

    async def exchange_code(code: str) -> str:
        if code != "good-code":
            raise github.GitHubError("GitHub did not accept the sign-in code")
        return "github-token"

    async def fetch_profile(github_token: str) -> github.GitHubProfile:
        assert github_token == "github-token"
        return current["profile"]

    monkeypatch.setattr(github, "exchange_code", exchange_code)
    monkeypatch.setattr(github, "fetch_profile", fetch_profile)
    return lambda profile: current.update(profile=profile)


async def sign_in(client, code="good-code"):
    """Walk the whole flow like a browser; return the callback response."""
    login = await client.get("/api/v1/auth/github/login")
    state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    return await client.get("/api/v1/auth/github/callback", params={"code": code, "state": state})


async def access_token(client) -> str:
    return (await client.post("/api/v1/auth/refresh")).json()["access_token"]


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def user_count(session) -> int:
    return await session.scalar(select(func.count()).select_from(User))


# --- login redirect -------------------------------------------------------


async def test_login_redirects_to_github_with_state(client):
    response = await client.get("/api/v1/auth/github/login")

    assert response.status_code == 302
    url = urlparse(response.headers["location"])
    query = parse_qs(url.query)
    assert url.netloc == "github.com" and url.path == "/login/oauth/authorize"
    assert query["scope"] == ["read:user"]
    assert len(query["state"][0]) >= 32
    cookie = response.headers["set-cookie"]
    assert f"oauth_state={query['state'][0]}" in cookie
    assert "HttpOnly" in cookie and "Path=/api/v1/auth" in cookie


async def test_each_login_gets_a_new_state(client):
    first = await client.get("/api/v1/auth/github/login")
    second = await client.get("/api/v1/auth/github/login")
    assert first.headers["location"] != second.headers["location"]


# --- callback -------------------------------------------------------------


async def test_new_user_is_created_and_signed_in(client, session, github_says):
    response = await sign_in(client)

    assert response.status_code == 302
    assert response.headers["location"] == settings.web_origin
    cookies = response.headers.get_list("set-cookie")
    refresh = next(c for c in cookies if c.startswith("refresh_token="))
    assert "HttpOnly" in refresh and "SameSite=lax" in refresh and "Path=/api/v1/auth" in refresh

    user = await session.scalar(select(User))
    assert (user.github_id, user.username, user.display_name) == (1001, "dane", "Dane")
    assert user.avatar_url == "https://a.test/d.png"
    assert user.is_admin is False


async def test_returning_user_is_reused_and_profile_refreshed(client, session, github_says):
    await sign_in(client)
    github_says(
        github.GitHubProfile(id=1001, login="dane-renamed", name="New Name", avatar_url=None)
    )

    await sign_in(client)

    assert await user_count(session) == 1
    user = await session.scalar(select(User))
    assert (user.username, user.display_name, user.avatar_url) == ("dane-renamed", "New Name", None)


async def test_cli_created_user_is_linked_and_keeps_channel(client, session, github_says):
    # The CLI stored the name with different capitals than GitHub reports.
    channel = await create_channel(session, username="Dane", slug="crewone2", name="crewone2")

    await sign_in(client)

    assert await user_count(session) == 1
    user = await session.scalar(select(User))
    assert user.github_id == 1001 and user.username == "dane"
    assert (await session.get(Channel, channel.id)).owner_id == user.id
    me = await client.get("/api/v1/me", headers=bearer(await access_token(client)))
    assert me.json()["channel_slug"] == "crewone2"


async def test_username_already_linked_to_another_github_account_is_not_claimed(
    client, session, github_says
):
    await sign_in(client)  # github id 1001 owns "dane"
    client.cookies.clear()
    # Someone else now holds the GitHub name "dane" (the first person renamed).
    github_says(github.GitHubProfile(id=2002, login="dane", name=None, avatar_url=None))

    await sign_in(client)

    assert await user_count(session) == 2
    newcomer = await session.scalar(select(User).where(User.github_id == 2002))
    original = await session.scalar(select(User).where(User.github_id == 1001))
    assert newcomer.username == "dane"
    assert original.username != "dane"


@pytest.mark.parametrize("state", [None, "", "wrong-state"])
async def test_bad_state_signs_nobody_in(client, session, github_says, state):
    await client.get("/api/v1/auth/github/login")
    params = {"code": "good-code"} | ({"state": state} if state is not None else {})

    response = await client.get("/api/v1/auth/github/callback", params=params)

    assert response.status_code == 400
    assert "refresh_token" not in response.headers.get("set-cookie", "")
    assert await user_count(session) == 0


async def test_callback_without_starting_a_login_is_rejected(client, session, github_says):
    response = await client.get(
        "/api/v1/auth/github/callback", params={"code": "good-code", "state": "anything"}
    )
    assert response.status_code == 400
    assert await user_count(session) == 0


async def test_code_rejected_by_github_signs_nobody_in(client, session, github_says):
    response = await sign_in(client, code="bad-code")
    assert response.status_code == 400
    assert "refresh_token" not in response.headers.get("set-cookie", "")
    assert await user_count(session) == 0


# --- refresh, logout ------------------------------------------------------


async def test_refresh_returns_a_working_access_token(client, github_says):
    await sign_in(client)

    response = await client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    me = await client.get("/api/v1/me", headers=bearer(response.json()["access_token"]))
    assert me.status_code == 200


async def test_refresh_without_cookie_is_401(client):
    response = await client.post("/api/v1/auth/refresh")
    assert response.status_code == 401


async def test_refresh_rejects_an_access_token_in_the_cookie(client, github_says):
    await sign_in(client)
    token = await access_token(client)
    client.cookies.clear()

    response = await client.post(
        "/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={token}"}
    )

    assert response.status_code == 401


async def test_logout_ends_the_session(client, github_says):
    await sign_in(client)

    response = await client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401


# --- /me ------------------------------------------------------------------


async def test_me_returns_the_signed_in_user(client, session, github_says):
    await sign_in(client)
    user = await session.scalar(select(User))

    response = await client.get("/api/v1/me", headers=bearer(await access_token(client)))

    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "username": "dane",
        "display_name": "Dane",
        "avatar_url": "https://a.test/d.png",
        "is_admin": False,
        "channel_slug": None,
    }


async def test_me_without_token_is_401(client):
    response = await client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_me_rejects_bad_tokens(client, session, github_says):
    await sign_in(client)
    user = await session.scalar(select(User))
    good = tokens.create_token(user.id, "access")
    head, payload, signature = good.split(".")
    bad_tokens = {
        "garbage": "not-a-token",
        "tampered signature": f"{head}.{payload}.{signature[:-2]}xx",
        "expired": tokens.create_token(user.id, "access", lifetime=timedelta(seconds=-1)),
        "refresh token used as access": tokens.create_token(user.id, "refresh"),
        "user that does not exist": tokens.create_token(999999, "access"),
    }

    for name, token in bad_tokens.items():
        response = await client.get("/api/v1/me", headers=bearer(token))
        assert response.status_code == 401, name


async def test_token_signed_with_another_secret_is_rejected(client, session, github_says):
    import jwt

    await sign_in(client)
    user = await session.scalar(select(User))
    forged = jwt.encode(
        {"sub": str(user.id), "type": "access", "exp": 9999999999}, "x" * 64, algorithm="HS256"
    )
    unsigned = jwt.encode({"sub": str(user.id), "type": "access", "exp": 9999999999}, "", "none")

    for token in (forged, unsigned):
        assert (await client.get("/api/v1/me", headers=bearer(token))).status_code == 401


# --- views by signed-in users ---------------------------------------------


async def test_signed_in_views_dedupe_by_user_not_by_browser(client, session, github_says):
    await sign_in(client)
    user = await session.scalar(select(User))
    channel = Channel(owner_id=user.id, slug="c", name="c", is_approved=True)
    session.add(channel)
    await session.flush()
    video = Video(channel_id=channel.id, youtube_id="aaaaaaaaaaa", title="A video")
    session.add(video)
    await session.flush()
    token = await access_token(client)
    url = f"/api/v1/videos/{video.id}/view"

    first = await client.post(url, headers=bearer(token) | {"User-Agent": "Laptop"})
    second = await client.post(url, headers=bearer(token) | {"User-Agent": "Phone"})
    anonymous = await client.post(url, headers={"User-Agent": "Phone"})
    bad = await client.post(url, headers=bearer("not-a-token"))

    assert first.json() == {"view_count": 1, "counted": True}
    assert second.json() == {"view_count": 1, "counted": False}  # same person, other device
    assert anonymous.json() == {"view_count": 2, "counted": True}
    assert bad.status_code == 401
    stored = set(await session.scalars(select(VideoView.viewer_hash)))
    assert f"user:{user.id}" in stored
