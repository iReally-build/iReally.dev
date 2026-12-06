from datetime import UTC, datetime, timedelta

import pytest

from app.models import Channel, Project, User, Video

T0 = datetime(2026, 1, 1, tzinfo=UTC)


class Seed:
    """Small helpers to put rows in the test session."""

    def __init__(self, session):
        self.session = session
        self.count = 0

    async def channel(self, slug="crewone2", approved=True) -> Channel:
        user = User(username=f"owner-of-{slug}")
        self.session.add(user)
        await self.session.flush()
        channel = Channel(owner_id=user.id, slug=slug, name=slug.title(), is_approved=approved)
        self.session.add(channel)
        await self.session.flush()
        return channel

    async def project(self, channel, slug="ireally") -> Project:
        project = Project(channel_id=channel.id, slug=slug, name="iReally", repo_url="https://r.t")
        self.session.add(project)
        await self.session.flush()
        return project

    async def video(self, channel, *, views=0, day=0, project=None, episode=None) -> Video:
        self.count += 1
        video = Video(
            channel_id=channel.id,
            project_id=project.id if project else None,
            youtube_id=f"video{self.count:06d}",
            title=f"Video {self.count}",
            view_count=views,
            published_at=T0 + timedelta(days=day),
            episode_number=episode,
        )
        self.session.add(video)
        await self.session.flush()
        return video


@pytest.fixture
def seed(session) -> Seed:
    return Seed(session)


async def walk(client, url, **params) -> tuple[list[int], int]:
    """Follow next_cursor to the end; return all video ids and the page count."""
    ids, pages = [], 0
    while True:
        response = await client.get(url, params=params)
        assert response.status_code == 200
        page = response.json()
        ids += [item["id"] for item in page["items"]]
        pages += 1
        if page["next_cursor"] is None:
            return ids, pages
        params["cursor"] = page["next_cursor"]


# --- GET /videos ---------------------------------------------------------


async def test_empty_feed(client):
    response = await client.get("/api/v1/videos")
    assert response.status_code == 200
    assert response.json() == {"items": [], "next_cursor": None}


async def test_popular_is_the_default_and_orders_by_views_then_newest(client, seed):
    channel = await seed.channel()
    few = await seed.video(channel, views=1, day=5)
    many = await seed.video(channel, views=9, day=0)
    tie_old = await seed.video(channel, views=5, day=1)
    tie_new = await seed.video(channel, views=5, day=2)
    expected = [many.id, tie_new.id, tie_old.id, few.id]

    for params in ({}, {"sort": "popular"}):
        response = await client.get("/api/v1/videos", params=params)
        assert [item["id"] for item in response.json()["items"]] == expected


async def test_new_orders_by_published_date(client, seed):
    channel = await seed.channel()
    old = await seed.video(channel, views=100, day=0)
    new = await seed.video(channel, views=0, day=2)
    middle = await seed.video(channel, views=50, day=1)

    response = await client.get("/api/v1/videos", params={"sort": "new"})
    assert [item["id"] for item in response.json()["items"]] == [new.id, middle.id, old.id]


@pytest.mark.parametrize("sort", ["popular", "new"])
@pytest.mark.parametrize("limit", [1, 2, 3])
async def test_cursor_walks_every_video_once_in_order(client, seed, sort, limit):
    channel = await seed.channel()
    # Repeated view counts and dates, so paging has to rely on the tiebreaks.
    for views, day in [(3, 0), (3, 0), (3, 1), (0, 1), (7, 2), (0, 2), (0, 2)]:
        await seed.video(channel, views=views, day=day)

    everything = await client.get("/api/v1/videos", params={"sort": sort, "limit": 50})
    expected = [item["id"] for item in everything.json()["items"]]
    assert len(expected) == 7

    ids, pages = await walk(client, "/api/v1/videos", sort=sort, limit=limit)
    assert ids == expected
    assert pages >= 3


async def test_video_in_feed_includes_channel_and_project(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    await seed.video(channel, project=project, episode=1)
    await seed.video(channel)

    items = (await client.get("/api/v1/videos", params={"sort": "new"})).json()["items"]
    assert {item["channel"]["slug"] for item in items} == {"crewone2"}
    assert sorted(item["project"] is None for item in items) == [False, True]
    with_project = next(item for item in items if item["project"])
    assert with_project["project"] == {"slug": "ireally", "name": "iReally"}
    assert with_project["episode_number"] == 1


@pytest.mark.parametrize(
    "params",
    [
        {"sort": "oldest"},
        {"limit": 0},
        {"limit": 51},
        {"limit": "many"},
        {"cursor": "garbage"},
        # A valid cursor for sort=new is not valid for sort=popular.
        {"sort": "popular", "cursor": "WyIyMDI2LTAxLTAxVDAwOjAwOjAwKzAwOjAwIiwxXQ"},
    ],
)
async def test_bad_query_parameters_are_client_errors(client, params):
    response = await client.get("/api/v1/videos", params=params)
    assert response.status_code in (400, 422)
    assert "detail" in response.json()


# --- GET /videos/{id} ----------------------------------------------------


async def test_get_video(client, seed):
    channel = await seed.channel()
    video = await seed.video(channel, views=4)

    response = await client.get(f"/api/v1/videos/{video.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["youtube_id"] == video.youtube_id
    assert body["view_count"] == 4
    assert body["channel"] == {"slug": "crewone2", "name": "Crewone2", "avatar_url": None}
    assert body["project"] is None


async def test_unknown_video_is_404(client):
    response = await client.get("/api/v1/videos/999999")
    assert response.status_code == 404
    assert response.json() == {"detail": "No video with id 999999"}


@pytest.mark.parametrize("video_id", ["abc", "0", "99999999999999999999"])
async def test_impossible_video_ids_are_client_errors(client, video_id):
    assert (await client.get(f"/api/v1/videos/{video_id}")).status_code == 422


# --- channels and projects ------------------------------------------------


async def test_get_channel(client, seed):
    await seed.channel()
    response = await client.get("/api/v1/channels/crewone2")
    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "crewone2"
    assert body["subscriber_count"] == 0
    assert "owner_id" not in body and "is_approved" not in body


async def test_channel_videos_are_newest_first_and_paged(client, seed):
    channel = await seed.channel()
    other = await seed.channel("other")
    old = await seed.video(channel, views=99, day=0)
    new = await seed.video(channel, day=2)
    middle = await seed.video(channel, day=1)
    await seed.video(other, day=3)

    ids, pages = await walk(client, "/api/v1/channels/crewone2/videos", limit=2)
    assert ids == [new.id, middle.id, old.id]
    assert pages == 2


async def test_project_with_videos_in_episode_order(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    two = await seed.video(channel, project=project, episode=2, day=0)
    extra_new = await seed.video(channel, project=project, day=9)
    one = await seed.video(channel, project=project, episode=1, day=5)
    extra_old = await seed.video(channel, project=project, day=3)
    await seed.video(channel)  # not in the project

    response = await client.get("/api/v1/channels/crewone2/projects/ireally")
    assert response.status_code == 200
    body = response.json()
    assert body["project"]["slug"] == "ireally"
    assert body["project"]["repo_url"] == "https://r.t"
    assert body["project"]["channel"]["slug"] == "crewone2"
    # Numbered episodes first, then the rest by date.
    assert [v["id"] for v in body["videos"]] == [one.id, two.id, extra_old.id, extra_new.id]


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/channels/missing",
        "/api/v1/channels/missing/videos",
        "/api/v1/channels/missing/projects/ireally",
        "/api/v1/channels/crewone2/projects/missing",
    ],
)
async def test_unknown_slugs_are_404(client, seed, path):
    await seed.project(await seed.channel())
    response = await client.get(path)
    assert response.status_code == 404
    assert "detail" in response.json()


async def test_unapproved_channel_is_hidden_everywhere(client, seed):
    visible = await seed.channel()
    shown = await seed.video(visible)
    pending = await seed.channel("pending", approved=False)
    project = await seed.project(pending)
    hidden = await seed.video(pending, views=1000, project=project)

    for sort in ("popular", "new"):
        items = (await client.get("/api/v1/videos", params={"sort": sort})).json()["items"]
        assert [item["id"] for item in items] == [shown.id]

    for path in (
        f"/api/v1/videos/{hidden.id}",
        "/api/v1/channels/pending",
        "/api/v1/channels/pending/videos",
        "/api/v1/channels/pending/projects/ireally",
    ):
        assert (await client.get(path)).status_code == 404


# --- previous / next episode on GET /videos/{id} --------------------------


async def neighbours(client, video) -> tuple[int | None, int | None]:
    """The ids of the previous and next video, as the API reports them."""
    body = (await client.get(f"/api/v1/videos/{video.id}")).json()
    previous, following = body["previous_video"], body["next_video"]
    return (previous and previous["id"], following and following["id"])


async def test_first_middle_and_last_episode(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    # Added out of order on purpose: the episode number decides, not the date.
    three = await seed.video(channel, project=project, episode=3, day=0)
    one = await seed.video(channel, project=project, episode=1, day=1)
    two = await seed.video(channel, project=project, episode=2, day=2)

    assert await neighbours(client, one) == (None, two.id)
    assert await neighbours(client, two) == (one.id, three.id)
    assert await neighbours(client, three) == (two.id, None)


async def test_neighbour_carries_what_a_link_needs(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    one = await seed.video(channel, project=project, episode=1)
    two = await seed.video(channel, project=project, episode=2)

    body = (await client.get(f"/api/v1/videos/{one.id}")).json()
    assert body["previous_video"] is None
    assert body["next_video"] == {
        "id": two.id,
        "title": two.title,
        "episode_number": 2,
        "thumbnail_url": None,
    }


async def test_video_without_project_has_no_neighbours(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    await seed.video(channel, project=project, episode=1)
    loose = await seed.video(channel)
    await seed.video(channel)  # another loose video is not a neighbour either

    assert await neighbours(client, loose) == (None, None)


async def test_only_video_of_a_project_has_no_neighbours(client, seed):
    channel = await seed.channel()
    only = await seed.video(channel, project=await seed.project(channel), episode=1)

    assert await neighbours(client, only) == (None, None)


async def test_videos_sharing_an_episode_number_do_not_loop(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    # Same number and same date: only the id tells them apart.
    first = await seed.video(channel, project=project, episode=1)
    second = await seed.video(channel, project=project, episode=1)
    third = await seed.video(channel, project=project, episode=2)

    assert await neighbours(client, first) == (None, second.id)
    assert await neighbours(client, second) == (first.id, third.id)
    assert await neighbours(client, third) == (second.id, None)


async def test_next_walks_the_project_page_order(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    two = await seed.video(channel, project=project, episode=2, day=0)
    await seed.video(channel, project=project, day=9)  # no number: goes last
    one = await seed.video(channel, project=project, episode=1, day=5)
    await seed.video(channel, project=project, day=3)  # no number, but older
    await seed.video(channel)  # not in the project

    page = (await client.get("/api/v1/channels/crewone2/projects/ireally")).json()
    expected = [video["id"] for video in page["videos"]]
    assert expected[:2] == [one.id, two.id]

    # Forwards from the first video, then backwards from the last.
    forwards, current = [], one.id
    while current is not None:
        forwards.append(current)
        current = (await client.get(f"/api/v1/videos/{current}")).json()["next_video"]
        current = current and current["id"]
    assert forwards == expected

    backwards, current = [], expected[-1]
    while current is not None:
        backwards.append(current)
        current = (await client.get(f"/api/v1/videos/{current}")).json()["previous_video"]
        current = current and current["id"]
    assert backwards == expected[::-1]


async def test_neighbours_never_come_from_another_project(client, seed):
    channel = await seed.channel()
    mine = await seed.project(channel)
    other = await seed.project(channel, slug="other")
    await seed.video(channel, project=other, episode=1)
    video = await seed.video(channel, project=mine, episode=2)
    await seed.video(channel, project=other, episode=3)

    assert await neighbours(client, video) == (None, None)


async def test_lists_do_not_carry_neighbours(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel)
    await seed.video(channel, project=project, episode=1)
    await seed.video(channel, project=project, episode=2)

    for url in ["/api/v1/videos", "/api/v1/channels/crewone2/videos"]:
        for item in (await client.get(url)).json()["items"]:
            assert "next_video" not in item and "previous_video" not in item
    page = (await client.get("/api/v1/channels/crewone2/projects/ireally")).json()
    assert all("next_video" not in video for video in page["videos"])
