from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.models import (
    AdminAction,
    Channel,
    Like,
    Project,
    Subscription,
    User,
    Video,
    VideoView,
)
from app.services import tokens
from app.services.errors import NotFoundError
from app.services.users import set_admin


def auth(user: User) -> dict:
    return {"Authorization": f"Bearer {tokens.create_token(user.id, 'access')}"}


class World:
    def __init__(self, session, client):
        self.session = session
        self.client = client
        self.count = 0

    async def user(self, admin=False) -> User:
        self.count += 1
        user = User(username=f"user{self.count}", github_id=self.count, is_admin=admin)
        self.session.add(user)
        await self.session.flush()
        return user

    async def channel(self, slug, approved=False, age_days=0) -> Channel:
        owner = await self.user()
        channel = Channel(owner_id=owner.id, slug=slug, name=slug.title(), is_approved=approved)
        self.session.add(channel)
        await self.session.flush()
        if age_days:
            await self.session.execute(
                update(Channel)
                .where(Channel.id == channel.id)
                .values(created_at=func.now() - timedelta(days=age_days))
            )
        return channel

    async def video(self, channel, project=None) -> Video:
        self.count += 1
        video = Video(
            channel_id=channel.id,
            youtube_id=f"video{self.count:06d}",
            title=f"Video {self.count}",
            project_id=project.id if project else None,
        )
        self.session.add(video)
        await self.session.flush()
        return video

    async def count_rows(self, model) -> int:
        return await self.session.scalar(select(func.count()).select_from(model))

    async def actions(self) -> list[tuple]:
        rows = await self.session.scalars(select(AdminAction).order_by(AdminAction.id))
        return [(a.action, a.target_type, a.target_id, a.description) for a in rows]


@pytest.fixture
def world(session, client) -> World:
    return World(session, client)


@pytest.fixture
async def admin(world) -> dict:
    """Headers that sign requests in as an admin."""
    return auth(await world.user(admin=True))


# --- who gets in -------------------------------------------------------------

ROUTES = [
    ("GET", "/channels"),
    ("GET", "/channels/1"),
    ("POST", "/channels/1/approve"),
    ("POST", "/channels/1/unapprove"),
    ("DELETE", "/channels/1"),
    ("DELETE", "/videos/1"),
    ("GET", "/actions"),
]


@pytest.mark.parametrize(("method", "path"), ROUTES)
async def test_admin_routes_are_401_signed_out_and_403_for_normal_users(
    world, client, method, path
):
    channel = await world.channel("target")
    video = await world.video(channel)
    path = path.replace("/channels/1", f"/channels/{channel.id}")
    path = path.replace("/videos/1", f"/videos/{video.id}")
    normal_user = auth(await world.user())

    signed_out = await client.request(method, f"/api/v1/admin{path}")
    forbidden = await client.request(method, f"/api/v1/admin{path}", headers=normal_user)
    owner = await world.session.get(User, channel.owner_id)
    as_owner = await client.request(method, f"/api/v1/admin{path}", headers=auth(owner))

    assert signed_out.status_code == 401
    assert forbidden.status_code == 403
    assert as_owner.status_code == 403  # owning the channel does not make you an admin
    # Nothing happened.
    refreshed = await world.session.get(Channel, channel.id, populate_existing=True)
    assert refreshed is not None and refreshed.is_approved is False
    assert await world.count_rows(Video) == 1
    assert await world.count_rows(AdminAction) == 0


async def test_set_admin_grants_and_revokes(world, client, session):
    user = await world.user()
    headers = auth(user)
    assert (await client.get("/api/v1/admin/channels", headers=headers)).status_code == 403

    await set_admin(session, user.username.upper(), True)  # the name's case does not matter
    assert (await client.get("/api/v1/admin/channels", headers=headers)).status_code == 200
    assert (await client.get("/api/v1/me", headers=headers)).json()["is_admin"] is True

    await set_admin(session, user.username, False)
    assert (await client.get("/api/v1/admin/channels", headers=headers)).status_code == 403

    with pytest.raises(NotFoundError):
        await set_admin(session, "nobody", True)


# --- lists -------------------------------------------------------------------


async def test_pending_is_the_default_and_oldest_first(world, client, admin):
    newer = await world.channel("newer", age_days=1)
    oldest = await world.channel("oldest", age_days=5)
    await world.channel("live", approved=True, age_days=9)
    await world.video(oldest)
    await world.video(oldest)

    response = await client.get("/api/v1/admin/channels", headers=admin)

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["slug"] for item in items] == ["oldest", "newer"]
    owner = await world.session.get(User, oldest.owner_id)
    assert items[0]["owner_username"] == owner.username
    assert items[0]["video_count"] == 2
    assert items[1]["video_count"] == 0
    assert items[0]["is_approved"] is False
    assert items[1]["id"] == newer.id


async def test_approved_and_all_are_newest_first(world, client, admin):
    await world.channel("pending", age_days=1)
    await world.channel("old-live", approved=True, age_days=5)
    await world.channel("new-live", approved=True, age_days=2)

    def slugs(response):
        return [item["slug"] for item in response.json()["items"]]

    approved = await client.get("/api/v1/admin/channels?status=approved", headers=admin)
    everything = await client.get("/api/v1/admin/channels?status=all", headers=admin)

    assert slugs(approved) == ["new-live", "old-live"]
    assert slugs(everything) == ["pending", "new-live", "old-live"]
    assert (
        await client.get("/api/v1/admin/channels?status=nope", headers=admin)
    ).status_code == 422


@pytest.mark.parametrize("status", ["pending", "all"])
async def test_channel_list_pages_without_duplicates_or_gaps(world, client, admin, status):
    # Same creation time for all (one transaction), so the id tiebreak is used.
    for number in range(5):
        await world.channel(f"channel-{number}")
    everything = await client.get(f"/api/v1/admin/channels?status={status}&limit=50", headers=admin)
    expected = [item["id"] for item in everything.json()["items"]]
    assert len(expected) == 5

    ids, cursor = [], None
    while True:
        url = f"/api/v1/admin/channels?status={status}&limit=2" + (
            f"&cursor={cursor}" if cursor else ""
        )
        page = (await client.get(url, headers=admin)).json()
        ids += [item["id"] for item in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break

    assert ids == expected


async def test_channel_detail_shows_unapproved_content(world, client, admin, session):
    channel = await world.channel("pending")
    project = Project(channel_id=channel.id, slug="app", name="App")
    session.add(project)
    await session.flush()
    in_project = await world.video(channel, project)
    loose = await world.video(channel)

    response = await client.get(f"/api/v1/admin/channels/{channel.id}", headers=admin)

    assert response.status_code == 200
    body = response.json()
    assert body["channel"]["slug"] == "pending"
    assert body["channel"]["video_count"] == 2
    assert [p["slug"] for p in body["projects"]] == ["app"]
    assert {v["id"] for v in body["videos"]} == {in_project.id, loose.id}
    by_id = {v["id"]: v for v in body["videos"]}
    assert by_id[in_project.id]["project"] == {"slug": "app", "name": "App"}
    assert by_id[loose.id]["project"] is None
    assert (await client.get("/api/v1/admin/channels/999999", headers=admin)).status_code == 404


# --- approve / unapprove -----------------------------------------------------


async def test_approve_makes_channel_public_and_unapprove_hides_it(world, client, admin):
    channel = await world.channel("fresh")
    video = await world.video(channel)

    async def public_statuses() -> tuple[int, int, list[int]]:
        feed = (await client.get("/api/v1/videos")).json()["items"]
        return (
            (await client.get("/api/v1/channels/fresh")).status_code,
            (await client.get(f"/api/v1/videos/{video.id}")).status_code,
            [item["id"] for item in feed],
        )

    assert await public_statuses() == (404, 404, [])

    approved = await client.post(f"/api/v1/admin/channels/{channel.id}/approve", headers=admin)
    assert approved.status_code == 200
    assert approved.json()["channel"]["is_approved"] is True
    assert await public_statuses() == (200, 200, [video.id])

    hidden = await client.post(f"/api/v1/admin/channels/{channel.id}/unapprove", headers=admin)
    assert hidden.json()["channel"]["is_approved"] is False
    assert await public_statuses() == (404, 404, [])
    assert await world.count_rows(Video) == 1  # hidden, not deleted

    assert await world.actions() == [
        ("approve_channel", "channel", channel.id, "fresh"),
        ("unapprove_channel", "channel", channel.id, "fresh"),
    ]


async def test_approving_twice_changes_and_logs_once(world, client, admin):
    channel = await world.channel("fresh")
    url = f"/api/v1/admin/channels/{channel.id}/approve"

    first = await client.post(url, headers=admin)
    second = await client.post(url, headers=admin)
    never_approved = await world.channel("other")
    noop = await client.post(f"/api/v1/admin/channels/{never_approved.id}/unapprove", headers=admin)

    assert first.status_code == second.status_code == noop.status_code == 200
    assert second.json()["channel"]["is_approved"] is True
    assert len(await world.actions()) == 1


@pytest.mark.parametrize("action", ["approve", "unapprove"])
async def test_approving_unknown_channel_is_404(world, client, admin, action):
    response = await client.post(f"/api/v1/admin/channels/999999/{action}", headers=admin)
    assert response.status_code == 404
    assert await world.count_rows(AdminAction) == 0


# --- deleting ----------------------------------------------------------------


async def test_delete_video_removes_it_everywhere_with_its_likes_and_views(
    world, client, admin, session
):
    channel = await world.channel("live", approved=True)
    doomed = await world.video(channel)
    kept = await world.video(channel)
    fan = await world.user()
    await client.put(f"/api/v1/videos/{doomed.id}/like", headers=auth(fan))
    await client.put(f"/api/v1/videos/{kept.id}/like", headers=auth(fan))
    await client.post(f"/api/v1/videos/{doomed.id}/view")
    title = doomed.title

    response = await client.delete(f"/api/v1/admin/videos/{doomed.id}", headers=admin)

    assert response.status_code == 204
    assert (await client.get(f"/api/v1/videos/{doomed.id}")).status_code == 404
    feed = (await client.get("/api/v1/videos")).json()["items"]
    assert [item["id"] for item in feed] == [kept.id]
    assert await world.count_rows(Like) == 1
    assert await world.count_rows(VideoView) == 0
    assert await world.actions() == [("delete_video", "video", doomed.id, title)]
    again = await client.delete(f"/api/v1/admin/videos/{doomed.id}", headers=admin)
    assert again.status_code == 404
    assert len(await world.actions()) == 1


async def test_delete_channel_removes_everything_but_the_owner(world, client, admin, session):
    channel = await world.channel("doomed", approved=True)
    project = Project(channel_id=channel.id, slug="app", name="App")
    session.add(project)
    await session.flush()
    video = await world.video(channel, project)
    survivor = await world.channel("survivor", approved=True)
    survivor_video = await world.video(survivor)
    fan = auth(await world.user())
    for slug in ("doomed", "survivor"):
        await client.put(f"/api/v1/channels/{slug}/subscription", headers=fan)
    for video_id in (video.id, survivor_video.id):
        await client.put(f"/api/v1/videos/{video_id}/like", headers=fan)
        await client.post(f"/api/v1/videos/{video_id}/view")
    owner = await session.get(User, channel.owner_id)

    response = await client.delete(f"/api/v1/admin/channels/{channel.id}", headers=admin)

    assert response.status_code == 204
    assert (await client.get("/api/v1/channels/doomed")).status_code == 404
    feed = (await client.get("/api/v1/videos")).json()["items"]
    assert [item["id"] for item in feed] == [survivor_video.id]
    # One of each is left: the survivor's.
    for model in (Channel, Video, Like, VideoView, Subscription):
        assert await world.count_rows(model) == 1, model.__name__
    assert await world.count_rows(Project) == 0
    assert [
        v["id"] for v in (await client.get("/api/v1/me/feed", headers=fan)).json()["items"]
    ] == [survivor_video.id]
    assert await world.actions() == [("delete_channel", "channel", channel.id, "doomed")]

    # The owner still exists, is signed in, and can start again.
    me = await client.get("/api/v1/me", headers=auth(owner))
    assert me.status_code == 200 and me.json()["channel_slug"] is None
    recreated = await client.post(
        "/api/v1/me/channel", headers=auth(owner), json={"slug": "doomed", "name": "Second try"}
    )
    assert recreated.status_code == 201


async def test_delete_unknown_channel_is_404(world, client, admin):
    assert (await client.delete("/api/v1/admin/channels/999999", headers=admin)).status_code == 404
    assert await world.count_rows(AdminAction) == 0


# --- audit log ---------------------------------------------------------------


async def test_actions_are_listed_newest_first_with_admin_name_and_paged(world, client, session):
    admin_user = await world.user(admin=True)
    headers = auth(admin_user)
    channel = await world.channel("fresh")
    video = await world.video(channel)
    await client.post(f"/api/v1/admin/channels/{channel.id}/approve", headers=headers)
    await client.delete(f"/api/v1/admin/videos/{video.id}", headers=headers)
    await client.delete(f"/api/v1/admin/channels/{channel.id}", headers=headers)

    page_one = (await client.get("/api/v1/admin/actions?limit=2", headers=headers)).json()
    page_two = (
        await client.get(
            f"/api/v1/admin/actions?limit=2&cursor={page_one['next_cursor']}", headers=headers
        )
    ).json()

    actions = [item["action"] for item in page_one["items"] + page_two["items"]]
    assert actions == ["delete_channel", "delete_video", "approve_channel"]
    assert page_two["next_cursor"] is None
    first = page_one["items"][0]
    assert first["admin_username"] == admin_user.username
    assert (first["target_type"], first["target_id"], first["description"]) == (
        "channel",
        channel.id,
        "fresh",
    )
    assert first["created_at"]
