from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update

from app.models import Channel, Subscription, User, Video
from app.services import tokens

T0 = datetime(2026, 1, 1, tzinfo=UTC)


class World:
    """Helpers to create users, channels and videos and to call the API."""

    def __init__(self, session, client):
        self.session = session
        self.client = client
        self.count = 0

    async def user(self) -> dict:
        """Create a user; return the headers that sign requests in as them."""
        self.count += 1
        user = User(username=f"user{self.count}", github_id=self.count)
        self.session.add(user)
        await self.session.flush()
        return {"Authorization": f"Bearer {tokens.create_token(user.id, 'access')}"}

    async def channel(self, slug="crewone2", approved=True, name=None) -> Channel:
        owner = User(username=f"owner-of-{slug}")
        self.session.add(owner)
        await self.session.flush()
        channel = Channel(owner_id=owner.id, slug=slug, name=name or slug, is_approved=approved)
        self.session.add(channel)
        await self.session.flush()
        return channel

    async def video(self, channel, day=0) -> Video:
        self.count += 1
        video = Video(
            channel_id=channel.id,
            youtube_id=f"video{self.count:06d}",
            title=f"Video {self.count}",
            published_at=T0 + timedelta(days=day),
        )
        self.session.add(video)
        await self.session.flush()
        return video

    async def subscribe(self, slug, headers=None):
        return await self.client.put(f"/api/v1/channels/{slug}/subscription", headers=headers or {})

    async def unsubscribe(self, slug, headers=None):
        return await self.client.delete(
            f"/api/v1/channels/{slug}/subscription", headers=headers or {}
        )

    async def channel_json(self, slug, headers=None) -> dict:
        return (await self.client.get(f"/api/v1/channels/{slug}", headers=headers or {})).json()

    async def feed_ids(self, headers, **params) -> list[int]:
        response = await self.client.get("/api/v1/me/feed", headers=headers, params=params)
        assert response.status_code == 200
        return [item["id"] for item in response.json()["items"]]

    async def rows(self) -> int:
        return await self.session.scalar(select(func.count()).select_from(Subscription))


@pytest.fixture
def world(session, client) -> World:
    return World(session, client)


# --- subscribe / unsubscribe -----------------------------------------------


async def test_subscribe_then_unsubscribe(world):
    await world.channel()
    me = await world.user()

    subscribed = await world.subscribe("crewone2", me)
    assert subscribed.status_code == 200
    assert subscribed.json() == {"subscriber_count": 1, "subscribed": True}
    assert (await world.channel_json("crewone2", me))["subscriber_count"] == 1

    unsubscribed = await world.unsubscribe("crewone2", me)
    assert unsubscribed.status_code == 200
    assert unsubscribed.json() == {"subscriber_count": 0, "subscribed": False}
    assert await world.rows() == 0


async def test_subscribing_twice_counts_once(world):
    await world.channel()
    me = await world.user()

    await world.subscribe("crewone2", me)
    again = await world.subscribe("crewone2", me)

    assert again.json() == {"subscriber_count": 1, "subscribed": True}
    assert await world.rows() == 1


async def test_unsubscribing_twice_or_without_subscription_is_fine(world):
    await world.channel()
    me = await world.user()

    never = await world.unsubscribe("crewone2", me)
    assert never.status_code == 200
    assert never.json() == {"subscriber_count": 0, "subscribed": False}

    await world.subscribe("crewone2", me)
    await world.unsubscribe("crewone2", me)
    again = await world.unsubscribe("crewone2", me)
    assert again.json() == {"subscriber_count": 0, "subscribed": False}


async def test_count_never_goes_below_zero(world, session):
    channel = await world.channel()
    me = await world.user()
    await world.subscribe("crewone2", me)
    # Simulate a counter that drifted out of step with the subscriptions table.
    await session.execute(
        update(Channel).where(Channel.id == channel.id).values(subscriber_count=0)
    )

    response = await world.unsubscribe("crewone2", me)

    assert response.json() == {"subscriber_count": 0, "subscribed": False}


async def test_two_users_subscribe_independently(world):
    await world.channel()
    first, second = await world.user(), await world.user()

    await world.subscribe("crewone2", first)
    both = await world.subscribe("crewone2", second)
    assert both.json() == {"subscriber_count": 2, "subscribed": True}

    one_left = await world.unsubscribe("crewone2", first)
    assert one_left.json() == {"subscriber_count": 1, "subscribed": False}
    assert (await world.channel_json("crewone2", second))["subscribed_by_me"] is True
    assert (await world.channel_json("crewone2", first))["subscribed_by_me"] is False


async def test_owner_can_subscribe_to_their_own_channel(world, session):
    channel = await world.channel()
    owner = {"Authorization": f"Bearer {tokens.create_token(channel.owner_id, 'access')}"}

    response = await world.subscribe("crewone2", owner)

    assert response.json() == {"subscriber_count": 1, "subscribed": True}


@pytest.mark.parametrize("action", ["subscribe", "unsubscribe"])
async def test_signed_out_is_401_and_changes_nothing(world, action):
    await world.channel()
    await world.subscribe("crewone2", await world.user())

    for headers in ({}, {"Authorization": "Bearer not-a-token"}):
        response = await getattr(world, action)("crewone2", headers)
        assert response.status_code == 401

    assert (await world.channel_json("crewone2"))["subscriber_count"] == 1
    assert await world.rows() == 1


@pytest.mark.parametrize("action", ["subscribe", "unsubscribe"])
async def test_unknown_and_unapproved_channels_are_404(world, action):
    await world.channel("pending", approved=False)
    me = await world.user()

    for slug in ("missing", "pending"):
        response = await getattr(world, action)(slug, me)
        assert response.status_code == 404
    assert await world.rows() == 0


async def test_subscribed_by_me_on_channel(world):
    await world.channel()
    me, someone_else = await world.user(), await world.user()
    await world.subscribe("crewone2", me)

    assert (await world.channel_json("crewone2", me))["subscribed_by_me"] is True
    assert (await world.channel_json("crewone2", someone_else))["subscribed_by_me"] is False
    anonymous = await world.channel_json("crewone2")
    assert anonymous["subscribed_by_me"] is False
    assert anonymous["subscriber_count"] == 1


# --- feed -------------------------------------------------------------------


async def test_feed_is_empty_when_following_nobody(world, client):
    await world.video(await world.channel())
    me = await world.user()

    response = await client.get("/api/v1/me/feed", headers=me)

    assert response.status_code == 200
    assert response.json() == {"items": [], "next_cursor": None}


async def test_feed_has_only_subscribed_channels_newest_first(world):
    followed, also_followed, ignored = (
        await world.channel("one"),
        await world.channel("two"),
        await world.channel("three"),
    )
    old = await world.video(followed, day=0)
    newest = await world.video(also_followed, day=5)
    middle = await world.video(followed, day=2)
    await world.video(ignored, day=9)
    me = await world.user()
    await world.subscribe("one", me)
    await world.subscribe("two", me)

    assert await world.feed_ids(me) == [newest.id, middle.id, old.id]

    await world.unsubscribe("two", me)
    assert await world.feed_ids(me) == [middle.id, old.id]


async def test_feeds_are_per_user(world):
    one, two = await world.channel("one"), await world.channel("two")
    video_one, video_two = await world.video(one), await world.video(two)
    first, second = await world.user(), await world.user()
    await world.subscribe("one", first)
    await world.subscribe("two", second)

    assert await world.feed_ids(first) == [video_one.id]
    assert await world.feed_ids(second) == [video_two.id]


async def test_feed_pages_without_duplicates_or_gaps(world, client):
    channel, other = await world.channel("one"), await world.channel("two")
    # Repeated dates, so paging has to rely on the id tiebreak.
    for day in (0, 0, 1, 1, 1, 2, 3):
        await world.video(channel, day=day)
    await world.video(other, day=1)
    me = await world.user()
    await world.subscribe("one", me)
    expected = await world.feed_ids(me, limit=50)
    assert len(expected) == 7

    ids, pages, cursor = [], 0, None
    while True:
        params = {"limit": 3} | ({"cursor": cursor} if cursor else {})
        page = (await client.get("/api/v1/me/feed", headers=me, params=params)).json()
        ids += [item["id"] for item in page["items"]]
        pages += 1
        cursor = page["next_cursor"]
        if cursor is None:
            break

    assert ids == expected
    assert pages == 3


async def test_feed_hides_channels_that_lost_approval(world, session):
    channel = await world.channel()
    await world.video(channel)
    me = await world.user()
    await world.subscribe("crewone2", me)
    await session.execute(update(Channel).where(Channel.id == channel.id).values(is_approved=False))

    assert await world.feed_ids(me) == []
    subscriptions = await world.client.get("/api/v1/me/subscriptions", headers=me)
    assert subscriptions.json() == []


async def test_feed_videos_carry_liked_by_me(world, client):
    video = await world.video(await world.channel())
    me = await world.user()
    await world.subscribe("crewone2", me)
    await client.put(f"/api/v1/videos/{video.id}/like", headers=me)

    page = (await client.get("/api/v1/me/feed", headers=me)).json()

    assert page["items"][0]["liked_by_me"] is True
    assert page["items"][0]["channel"]["slug"] == "crewone2"


async def test_feed_rejects_bad_cursor(world, client):
    me = await world.user()
    response = await client.get("/api/v1/me/feed", headers=me, params={"cursor": "garbage"})
    assert response.status_code == 400


# --- my subscriptions -------------------------------------------------------


async def test_my_subscriptions_are_ordered_by_name(world, client):
    await world.channel("z-slug", name="alpha")
    await world.channel("a-slug", name="Zulu")
    await world.channel("m-slug", name="Mike")
    await world.channel("unfollowed")
    me = await world.user()
    for slug in ("a-slug", "z-slug", "m-slug"):
        await world.subscribe(slug, me)

    response = await client.get("/api/v1/me/subscriptions", headers=me)

    assert response.status_code == 200
    assert [channel["name"] for channel in response.json()] == ["alpha", "Mike", "Zulu"]
    assert response.json()[0] == {"slug": "z-slug", "name": "alpha", "avatar_url": None}


@pytest.mark.parametrize("path", ["/api/v1/me/feed", "/api/v1/me/subscriptions"])
async def test_me_routes_need_sign_in(client, path):
    assert (await client.get(path)).status_code == 401
    bad = await client.get(path, headers={"Authorization": "Bearer not-a-token"})
    assert bad.status_code == 401
