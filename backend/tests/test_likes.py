import pytest
from sqlalchemy import func, select, update

from app.models import Channel, Like, Project, User, Video
from app.services import tokens


class World:
    """A channel with one video, plus helpers to make users and requests."""

    def __init__(self, session, client):
        self.session = session
        self.client = client
        self.users = 0

    async def user(self) -> dict:
        """Create a user; return the headers that sign requests in as them."""
        self.users += 1
        user = User(username=f"user{self.users}", github_id=self.users)
        self.session.add(user)
        await self.session.flush()
        return {"Authorization": f"Bearer {tokens.create_token(user.id, 'access')}"}

    async def channel(self, slug="crewone2", approved=True) -> Channel:
        owner = User(username=f"owner-of-{slug}")
        self.session.add(owner)
        await self.session.flush()
        channel = Channel(owner_id=owner.id, slug=slug, name=slug, is_approved=approved)
        self.session.add(channel)
        await self.session.flush()
        return channel

    async def video(self, channel, youtube_id="aaaaaaaaaaa", project=None) -> Video:
        video = Video(
            channel_id=channel.id,
            youtube_id=youtube_id,
            title="A video",
            project_id=project.id if project else None,
        )
        self.session.add(video)
        await self.session.flush()
        return video

    async def like(self, video_id, headers=None):
        return await self.client.put(f"/api/v1/videos/{video_id}/like", headers=headers or {})

    async def unlike(self, video_id, headers=None):
        return await self.client.delete(f"/api/v1/videos/{video_id}/like", headers=headers or {})

    async def get(self, video_id, headers=None) -> dict:
        return (await self.client.get(f"/api/v1/videos/{video_id}", headers=headers or {})).json()

    async def like_rows(self) -> int:
        return await self.session.scalar(select(func.count()).select_from(Like))


@pytest.fixture
def world(session, client) -> World:
    return World(session, client)


async def test_like_then_unlike(world):
    video = await world.video(await world.channel())
    me = await world.user()

    liked = await world.like(video.id, me)
    assert liked.status_code == 200
    assert liked.json() == {"like_count": 1, "liked": True}
    assert (await world.get(video.id, me))["like_count"] == 1

    unliked = await world.unlike(video.id, me)
    assert unliked.status_code == 200
    assert unliked.json() == {"like_count": 0, "liked": False}
    assert await world.like_rows() == 0


async def test_liking_twice_counts_once(world):
    video = await world.video(await world.channel())
    me = await world.user()

    await world.like(video.id, me)
    again = await world.like(video.id, me)

    assert again.json() == {"like_count": 1, "liked": True}
    assert await world.like_rows() == 1


async def test_unliking_twice_or_without_a_like_is_fine(world):
    video = await world.video(await world.channel())
    me = await world.user()

    never_liked = await world.unlike(video.id, me)
    assert never_liked.status_code == 200
    assert never_liked.json() == {"like_count": 0, "liked": False}

    await world.like(video.id, me)
    await world.unlike(video.id, me)
    again = await world.unlike(video.id, me)
    assert again.json() == {"like_count": 0, "liked": False}


async def test_count_never_goes_below_zero(world, session):
    video = await world.video(await world.channel())
    me = await world.user()
    await world.like(video.id, me)
    # Simulate a counter that drifted out of step with the likes table.
    await session.execute(update(Video).where(Video.id == video.id).values(like_count=0))

    response = await world.unlike(video.id, me)

    assert response.json() == {"like_count": 0, "liked": False}


async def test_two_users_like_independently(world):
    video = await world.video(await world.channel())
    first, second = await world.user(), await world.user()

    await world.like(video.id, first)
    both = await world.like(video.id, second)
    assert both.json() == {"like_count": 2, "liked": True}

    one_left = await world.unlike(video.id, first)
    assert one_left.json() == {"like_count": 1, "liked": False}
    assert (await world.get(video.id, second))["liked_by_me"] is True
    assert (await world.get(video.id, first))["liked_by_me"] is False


async def test_videos_are_liked_separately(world):
    channel = await world.channel()
    one = await world.video(channel, "aaaaaaaaaaa")
    two = await world.video(channel, "bbbbbbbbbbb")
    me = await world.user()

    await world.like(one.id, me)

    assert (await world.get(one.id, me))["like_count"] == 1
    assert (await world.get(two.id, me))["like_count"] == 0
    assert (await world.get(two.id, me))["liked_by_me"] is False


@pytest.mark.parametrize("action", ["like", "unlike"])
async def test_signed_out_is_401_and_changes_nothing(world, action):
    video = await world.video(await world.channel())
    await world.like(video.id, await world.user())

    for headers in ({}, {"Authorization": "Bearer not-a-token"}):
        response = await getattr(world, action)(video.id, headers)
        assert response.status_code == 401

    assert (await world.get(video.id))["like_count"] == 1
    assert await world.like_rows() == 1


@pytest.mark.parametrize("action", ["like", "unlike"])
async def test_unknown_and_unapproved_videos_are_404(world, action):
    hidden = await world.video(await world.channel("pending", approved=False))
    me = await world.user()

    for video_id in (999999, hidden.id):
        response = await getattr(world, action)(video_id, me)
        assert response.status_code == 404
    assert await world.like_rows() == 0


async def test_liked_by_me_on_video_detail(world):
    video = await world.video(await world.channel())
    me, someone_else = await world.user(), await world.user()
    await world.like(video.id, me)

    assert (await world.get(video.id, me))["liked_by_me"] is True
    assert (await world.get(video.id, someone_else))["liked_by_me"] is False
    anonymous = await world.get(video.id)
    assert anonymous["liked_by_me"] is False
    assert anonymous["like_count"] == 1


async def test_liked_by_me_on_every_list(world, session, client):
    channel = await world.channel()
    project = Project(channel_id=channel.id, slug="ireally", name="iReally")
    session.add(project)
    await session.flush()
    liked = await world.video(channel, "aaaaaaaaaaa", project=project)
    other = await world.video(channel, "bbbbbbbbbbb", project=project)
    me = await world.user()
    await world.like(liked.id, me)

    def flags(videos: list[dict]) -> dict[int, bool]:
        return {video["id"]: video["liked_by_me"] for video in videos}

    for headers, expected in (
        (me, {liked.id: True, other.id: False}),
        ({}, dict.fromkeys((liked.id, other.id), False)),
    ):
        feed = await client.get("/api/v1/videos", headers=headers)
        channel_videos = await client.get("/api/v1/channels/crewone2/videos", headers=headers)
        project_page = await client.get(
            "/api/v1/channels/crewone2/projects/ireally", headers=headers
        )
        assert flags(feed.json()["items"]) == expected
        assert flags(channel_videos.json()["items"]) == expected
        assert flags(project_page.json()["videos"]) == expected
