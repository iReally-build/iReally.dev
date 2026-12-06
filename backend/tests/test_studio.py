import pytest
from sqlalchemy import func, select, update

from app.models import Channel, Like, Project, User, Video
from app.services import tokens, youtube

URL_A = "https://youtu.be/aaaaaaaaaaa"
URL_B = "https://www.youtube.com/watch?v=bbbbbbbbbbb"


@pytest.fixture(autouse=True)
def fake_oembed(monkeypatch):
    async def fetch_metadata(youtube_id: str) -> youtube.VideoMetadata:
        return youtube.VideoMetadata(
            title=f"Title of {youtube_id}",
            thumbnail_url=f"https://i.ytimg.com/vi/{youtube_id}/hqdefault.jpg",
        )

    monkeypatch.setattr(youtube, "fetch_metadata", fetch_metadata)


class Creator:
    """One signed-in user and shortcuts for the Studio routes."""

    def __init__(self, client, user: User):
        self.client = client
        self.user = user
        self.headers = {"Authorization": f"Bearer {tokens.create_token(user.id, 'access')}"}

    async def call(self, method: str, path: str, json=None):
        return await self.client.request(
            method, f"/api/v1/me{path}", json=json, headers=self.headers
        )

    async def make_channel(self, slug="my-channel", **extra):
        return await self.call("POST", "/channel", {"slug": slug, "name": "My Channel"} | extra)

    async def make_project(self, slug="my-project", **extra):
        return await self.call("POST", "/projects", {"slug": slug, "name": "My Project"} | extra)

    async def add_video(self, url=URL_A, **extra):
        return await self.call("POST", "/videos", {"url": url} | extra)


@pytest.fixture
def new_creator(session, client):
    count = 0

    async def make() -> Creator:
        nonlocal count
        count += 1
        user = User(username=f"creator{count}", github_id=count)
        session.add(user)
        await session.flush()
        return Creator(client, user)

    return make


@pytest.fixture
async def creator(new_creator) -> Creator:
    return await new_creator()


async def approve(session, slug="my-channel"):
    await session.execute(update(Channel).where(Channel.slug == slug).values(is_approved=True))


# --- channel -----------------------------------------------------------------


async def test_no_channel_yet_is_404(creator):
    for method, path in (("GET", "/channel"), ("GET", "/projects"), ("GET", "/videos")):
        assert (await creator.call(method, path)).status_code == 404


async def test_create_channel_starts_unapproved_and_hidden(creator, client):
    response = await creator.make_channel(bio="  Hello  ", avatar_url="https://a.test/me.png")

    assert response.status_code == 201
    body = response.json()
    assert body["slug"] == "my-channel"
    assert body["bio"] == "Hello"  # whitespace trimmed
    assert body["is_approved"] is False
    assert (await creator.call("GET", "/channel")).json() == body
    # Invisible to the public until approved.
    assert (await client.get("/api/v1/channels/my-channel")).status_code == 404
    me = await client.get("/api/v1/me", headers=creator.headers)
    assert me.json()["channel_slug"] == "my-channel"


async def test_second_channel_is_409(creator):
    await creator.make_channel()
    response = await creator.make_channel(slug="another-one")
    assert response.status_code == 409
    assert "already has a channel" in response.json()["detail"]


async def test_taken_channel_slug_is_409(creator, new_creator):
    await creator.make_channel()
    response = await (await new_creator()).make_channel()
    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]


@pytest.mark.parametrize(
    "slug",
    [
        "ab",
        "a" * 41,
        "My-Channel",
        "my channel",
        "my_channel",
        "-start",
        "end-",
        "studio",
        "api",
        "c",
    ],
)
async def test_bad_channel_slugs_are_rejected(creator, slug):
    response = await creator.make_channel(slug=slug)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "slug"]


@pytest.mark.parametrize(
    "extra",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 81},
        {"bio": "x" * 2001},
        {"avatar_url": "javascript:alert(1)"},
        {"avatar_url": "ftp://files.test/a.png"},
        {"is_approved": True},  # cannot approve yourself
    ],
)
async def test_bad_channel_fields_are_rejected(creator, extra):
    response = await creator.make_channel(**extra)
    assert response.status_code == 422
    assert (await creator.call("GET", "/channel")).status_code == 404


async def test_update_channel_changes_only_sent_fields(creator):
    await creator.make_channel(bio="Old bio", avatar_url="https://a.test/me.png")

    response = await creator.call("PATCH", "/channel", {"name": "New Name", "bio": None})

    assert response.status_code == 200
    body = response.json()
    assert (body["name"], body["bio"]) == ("New Name", None)
    assert body["avatar_url"] == "https://a.test/me.png"  # not sent, so untouched
    assert body["slug"] == "my-channel"


@pytest.mark.parametrize(
    "body", [{"slug": "new-slug"}, {"is_approved": True}, {"name": None}, {"name": ""}]
)
async def test_update_channel_rejects_slug_approval_and_empty_name(creator, body):
    await creator.make_channel()
    response = await creator.call("PATCH", "/channel", body)
    assert response.status_code == 422
    current = (await creator.call("GET", "/channel")).json()
    assert (current["slug"], current["name"], current["is_approved"]) == (
        "my-channel",
        "My Channel",
        False,
    )


# --- projects ----------------------------------------------------------------


async def test_project_create_list_update_delete(creator):
    await creator.make_channel()

    created = await creator.make_project(description="About it", repo_url="https://r.test/x")
    assert created.status_code == 201
    assert created.json()["slug"] == "my-project"
    await creator.make_project(slug="second")
    listed = (await creator.call("GET", "/projects")).json()
    assert [project["slug"] for project in listed] == ["my-project", "second"]

    updated = await creator.call(
        "PATCH", "/projects/my-project", {"name": "Renamed", "repo_url": None}
    )
    assert updated.status_code == 200
    assert (updated.json()["name"], updated.json()["repo_url"]) == ("Renamed", None)
    assert updated.json()["description"] == "About it"

    assert (await creator.call("DELETE", "/projects/second")).status_code == 204
    assert len((await creator.call("GET", "/projects")).json()) == 1
    assert (await creator.call("DELETE", "/projects/second")).status_code == 404


async def test_duplicate_project_slug_is_409(creator):
    await creator.make_channel()
    await creator.make_project()
    response = await creator.make_project()
    assert response.status_code == 409
    assert "already has a project" in response.json()["detail"]


@pytest.mark.parametrize(
    "extra",
    [
        {"slug": "Bad Slug"},
        {"slug": "admin"},
        {"name": ""},
        {"url": "not-a-link"},
        {"description": "x" * 2001},
    ],
)
async def test_bad_project_fields_are_rejected(creator, extra):
    await creator.make_channel()
    assert (await creator.make_project(**extra)).status_code == 422
    assert (await creator.call("GET", "/projects")).json() == []


async def test_deleting_a_project_keeps_its_videos(creator, session):
    await creator.make_channel()
    await creator.make_project()
    video = (await creator.add_video(project_slug="my-project", episode_number=1)).json()
    assert video["project"] == {"slug": "my-project", "name": "My Project"}

    await creator.call("DELETE", "/projects/my-project")

    videos = (await creator.call("GET", "/videos")).json()["items"]
    assert [v["id"] for v in videos] == [video["id"]]
    assert videos[0]["project"] is None
    assert await session.scalar(select(func.count()).select_from(Project)) == 0


# --- videos ------------------------------------------------------------------


async def test_add_video_uses_oembed_and_optional_fields(creator):
    await creator.make_channel()
    await creator.make_project()

    response = await creator.add_video(
        project_slug="my-project", episode_number=3, description="Notes"
    )

    assert response.status_code == 201
    body = response.json()
    assert body["youtube_id"] == "aaaaaaaaaaa"
    assert body["title"] == "Title of aaaaaaaaaaa"
    assert body["thumbnail_url"].endswith("/aaaaaaaaaaa/hqdefault.jpg")
    assert (body["episode_number"], body["description"]) == (3, "Notes")
    assert body["project"]["slug"] == "my-project"


async def test_my_videos_are_newest_first_and_paged(creator, session):
    await creator.make_channel()
    first = (await creator.add_video(URL_A)).json()
    second = (await creator.add_video(URL_B)).json()
    third = (await creator.add_video("https://youtu.be/ccccccccccc")).json()
    # Everything in a test shares one transaction time; spread the dates out.
    for days, video in enumerate((first, second, third)):
        await session.execute(
            update(Video)
            .where(Video.id == video["id"])
            .values(published_at=func.now() + func.make_interval(0, 0, 0, days))
        )

    page_one = (await creator.call("GET", "/videos?limit=2")).json()
    page_two = (
        await creator.call("GET", f"/videos?limit=2&cursor={page_one['next_cursor']}")
    ).json()

    assert [v["id"] for v in page_one["items"]] == [third["id"], second["id"]]
    assert [v["id"] for v in page_two["items"]] == [first["id"]]
    assert page_two["next_cursor"] is None


async def test_duplicate_video_is_409(creator):
    await creator.make_channel()
    await creator.add_video(URL_A)
    response = await creator.add_video("https://www.youtube.com/watch?v=aaaaaaaaaaa")
    assert response.status_code == 409
    assert "already has video" in response.json()["detail"]


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"url": "https://vimeo.com/123"}, 400),
        ({"url": "not a url"}, 400),
        ({"url": ""}, 422),
        ({"url": URL_A, "episode_number": 0}, 422),
        ({"url": URL_A, "episode_number": 10000}, 422),
        ({"url": URL_A, "description": "x" * 2001}, 422),
        ({"url": URL_A, "project_slug": "no-such-project"}, 404),
        ({"url": URL_A, "title": "My own title"}, 422),
    ],
)
async def test_bad_videos_are_rejected(creator, body, status):
    await creator.make_channel()
    response = await creator.call("POST", "/videos", body)
    assert response.status_code == status
    assert "detail" in response.json()
    assert (await creator.call("GET", "/videos")).json()["items"] == []


async def test_video_unavailable_on_youtube_is_a_clear_400(creator, monkeypatch):
    async def fetch_metadata(youtube_id: str):
        raise youtube.YouTubeError(f"YouTube has no public or unlisted video '{youtube_id}'")

    monkeypatch.setattr(youtube, "fetch_metadata", fetch_metadata)
    await creator.make_channel()

    response = await creator.add_video()

    assert response.status_code == 400
    assert "no public or unlisted video" in response.json()["detail"]


async def test_update_video(creator):
    await creator.make_channel()
    await creator.make_project()
    await creator.make_project(slug="other-project")
    video = (await creator.add_video(project_slug="my-project", episode_number=1)).json()
    path = f"/videos/{video['id']}"

    renamed = await creator.call("PATCH", path, {"title": "Better title", "description": "New"})
    assert renamed.status_code == 200
    assert (renamed.json()["title"], renamed.json()["description"]) == ("Better title", "New")
    assert renamed.json()["project"]["slug"] == "my-project"  # untouched
    assert renamed.json()["episode_number"] == 1

    moved = await creator.call(
        "PATCH", path, {"project_slug": "other-project", "episode_number": 7}
    )
    assert moved.json()["project"]["slug"] == "other-project"
    assert moved.json()["episode_number"] == 7

    cleared = await creator.call("PATCH", path, {"project_slug": None, "episode_number": None})
    assert (cleared.json()["project"], cleared.json()["episode_number"]) == (None, None)
    assert cleared.json()["title"] == "Better title"


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"title": ""}, 422),
        ({"title": None}, 422),
        ({"title": "x" * 201}, 422),
        ({"episode_number": -1}, 422),
        ({"project_slug": "no-such-project"}, 404),
        ({"youtube_id": "ccccccccccc"}, 422),
        ({"view_count": 1000000}, 422),
    ],
)
async def test_bad_video_updates_change_nothing(creator, body, status):
    await creator.make_channel()
    video = (await creator.add_video()).json()

    response = await creator.call("PATCH", f"/videos/{video['id']}", body)

    assert response.status_code == status
    assert (await creator.call("GET", "/videos")).json()["items"] == [video]


# --- highlight ---------------------------------------------------------------


async def test_add_video_with_and_without_a_highlight(creator):
    await creator.make_channel()

    plain = await creator.add_video(URL_A)
    marked = await creator.add_video(URL_B, highlight_start_seconds=272)

    assert plain.json()["highlight_start_seconds"] is None
    assert (marked.status_code, marked.json()["highlight_start_seconds"]) == (201, 272)


async def test_set_change_and_clear_a_highlight(creator):
    await creator.make_channel()
    video = (await creator.add_video(episode_number=4)).json()
    path = f"/videos/{video['id']}"

    was_set = await creator.call("PATCH", path, {"highlight_start_seconds": 272})
    assert was_set.json()["highlight_start_seconds"] == 272

    # A PATCH that does not mention the highlight leaves it alone.
    renamed = await creator.call("PATCH", path, {"title": "Better title"})
    assert renamed.json()["highlight_start_seconds"] == 272

    changed = await creator.call("PATCH", path, {"highlight_start_seconds": 43200})
    assert changed.json()["highlight_start_seconds"] == 43200

    cleared = await creator.call("PATCH", path, {"highlight_start_seconds": None})
    assert cleared.json()["highlight_start_seconds"] is None
    assert cleared.json()["episode_number"] == 4  # untouched


@pytest.mark.parametrize("seconds", [0, -5, 43201, "4:32", 1.5])
async def test_bad_highlights_are_rejected_with_a_field_error(creator, seconds):
    await creator.make_channel()
    bad = {"highlight_start_seconds": seconds}

    created = await creator.call("POST", "/videos", {"url": URL_A} | bad)
    assert created.status_code == 422
    assert created.json()["detail"][0]["loc"] == ["body", "highlight_start_seconds"]
    assert (await creator.call("GET", "/videos")).json()["items"] == []

    video = (await creator.add_video(highlight_start_seconds=60)).json()
    updated = await creator.call("PATCH", f"/videos/{video['id']}", bad)
    assert updated.status_code == 422
    assert updated.json()["detail"][0]["loc"] == ["body", "highlight_start_seconds"]
    assert (await creator.call("GET", "/videos")).json()["items"] == [video]


async def test_public_routes_return_the_highlight(creator, client, session):
    await creator.make_channel()
    marked = (await creator.add_video(URL_A, highlight_start_seconds=272)).json()
    plain = (await creator.add_video(URL_B)).json()
    await approve(session)

    one = await client.get(f"/api/v1/videos/{marked['id']}")
    assert one.json()["highlight_start_seconds"] == 272
    assert (await client.get(f"/api/v1/videos/{plain['id']}")).json()[
        "highlight_start_seconds"
    ] is None

    feed = (await client.get("/api/v1/videos")).json()["items"]
    assert {v["id"]: v["highlight_start_seconds"] for v in feed} == {
        marked["id"]: 272,
        plain["id"]: None,
    }


async def test_another_creator_cannot_change_my_highlight(creator, new_creator):
    await creator.make_channel()
    video = (await creator.add_video(highlight_start_seconds=272)).json()
    intruder = await new_creator()
    await intruder.make_channel(slug="intruder")

    response = await intruder.call(
        "PATCH", f"/videos/{video['id']}", {"highlight_start_seconds": 5}
    )

    assert response.status_code == 404
    assert (await creator.call("GET", "/videos")).json()["items"] == [video]


async def test_delete_video_removes_it_and_its_likes(creator, session, client):
    await creator.make_channel()
    await approve(session)
    video = (await creator.add_video()).json()
    await client.put(f"/api/v1/videos/{video['id']}/like", headers=creator.headers)

    response = await creator.call("DELETE", f"/videos/{video['id']}")

    assert response.status_code == 204
    assert (await creator.call("GET", "/videos")).json()["items"] == []
    assert (await client.get(f"/api/v1/videos/{video['id']}")).status_code == 404
    assert await session.scalar(select(func.count()).select_from(Like)) == 0
    assert (await creator.call("DELETE", f"/videos/{video['id']}")).status_code == 404


# --- visibility and ownership --------------------------------------------------


async def test_unapproved_content_is_visible_in_studio_but_not_publicly(creator, client, session):
    await creator.make_channel()
    await creator.make_project()
    video = (await creator.add_video(project_slug="my-project")).json()

    assert len((await creator.call("GET", "/videos")).json()["items"]) == 1
    assert (await client.get("/api/v1/videos")).json()["items"] == []
    for path in (
        f"/api/v1/videos/{video['id']}",
        "/api/v1/channels/my-channel",
        "/api/v1/channels/my-channel/videos",
        "/api/v1/channels/my-channel/projects/my-project",
    ):
        assert (await client.get(path)).status_code == 404

    await approve(session)

    assert [v["id"] for v in (await client.get("/api/v1/videos")).json()["items"]] == [video["id"]]
    project_page = await client.get("/api/v1/channels/my-channel/projects/my-project")
    assert [v["id"] for v in project_page.json()["videos"]] == [video["id"]]


async def test_other_users_cannot_touch_my_things(creator, new_creator):
    await creator.make_channel()
    await creator.make_project()
    video = (await creator.add_video()).json()
    intruder = await new_creator()
    await intruder.make_channel(slug="intruder")

    attempts = [
        ("PATCH", "/projects/my-project", {"name": "Hacked"}),
        ("DELETE", "/projects/my-project", None),
        ("PATCH", f"/videos/{video['id']}", {"title": "Hacked"}),
        ("DELETE", f"/videos/{video['id']}", None),
    ]
    for method, path, body in attempts:
        response = await intruder.call(method, path, body)
        assert response.status_code == 404, (method, path)

    assert (await creator.call("GET", "/projects")).json()[0]["name"] == "My Project"
    assert (await creator.call("GET", "/videos")).json()["items"] == [video]
    # And the intruder's own lists do not show them.
    assert (await intruder.call("GET", "/projects")).json() == []
    assert (await intruder.call("GET", "/videos")).json()["items"] == []


async def test_same_slugs_and_videos_are_fine_in_different_channels(creator, new_creator):
    other = await new_creator()
    await creator.make_channel()
    await other.make_channel(slug="other-channel")

    for someone in (creator, other):
        assert (await someone.make_project()).status_code == 201
        assert (await someone.add_video(URL_A)).status_code == 201


ROUTES = [
    ("GET", "/channel"),
    ("POST", "/channel"),
    ("PATCH", "/channel"),
    ("GET", "/projects"),
    ("POST", "/projects"),
    ("PATCH", "/projects/x"),
    ("DELETE", "/projects/x"),
    ("GET", "/videos"),
    ("POST", "/videos"),
    ("PATCH", "/videos/1"),
    ("DELETE", "/videos/1"),
]


@pytest.mark.parametrize(("method", "path"), ROUTES)
async def test_every_studio_route_needs_sign_in(client, method, path):
    body = None if method in ("GET", "DELETE") else {"slug": "abc", "name": "x", "url": URL_A}
    response = await client.request(method, f"/api/v1/me{path}", json=body)
    assert response.status_code == 401
