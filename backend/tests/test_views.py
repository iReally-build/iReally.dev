from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.config import settings
from app.models import Channel, User, Video, VideoView

IP = "127.0.0.1"  # the address httpx's in-process transport reports


@pytest.fixture
async def channel(session) -> Channel:
    return await make_channel(session, "crewone2")


async def make_channel(session, slug, approved=True) -> Channel:
    user = User(username=f"owner-of-{slug}")
    session.add(user)
    await session.flush()
    channel = Channel(owner_id=user.id, slug=slug, name=slug, is_approved=approved)
    session.add(channel)
    await session.flush()
    return channel


async def make_video(session, channel, youtube_id="aaaaaaaaaaa") -> Video:
    video = Video(channel_id=channel.id, youtube_id=youtube_id, title="A video")
    session.add(video)
    await session.flush()
    return video


async def view(client, video_id, agent="Browser A", **headers):
    return await client.post(
        f"/api/v1/videos/{video_id}/view", headers={"User-Agent": agent, **headers}
    )


async def stored_count(client, video_id) -> int:
    """The count as the public API reports it."""
    return (await client.get(f"/api/v1/videos/{video_id}")).json()["view_count"]


async def test_first_view_counts(client, session, channel):
    video = await make_video(session, channel)

    response = await view(client, video.id)

    assert response.status_code == 200
    assert response.json() == {"view_count": 1, "counted": True}
    assert await stored_count(client, video.id) == 1


async def test_repeat_within_24_hours_does_not_count(client, session, channel):
    video = await make_video(session, channel)
    await view(client, video.id)

    response = await view(client, video.id)

    assert response.json() == {"view_count": 1, "counted": False}
    assert await stored_count(client, video.id) == 1
    assert await session.scalar(select(func.count()).select_from(VideoView)) == 1


@pytest.mark.parametrize(("hours_ago", "counts_again"), [(23, False), (25, True)])
async def test_repeat_counts_again_only_after_24_hours(
    client, session, channel, hours_ago, counts_again
):
    video = await make_video(session, channel)
    await view(client, video.id)
    # Pretend the first view happened some hours ago.
    await session.execute(
        update(VideoView).values(created_at=func.now() - timedelta(hours=hours_ago))
    )

    response = await view(client, video.id)

    assert response.json() == {"view_count": 2 if counts_again else 1, "counted": counts_again}


async def test_different_viewers_both_count(client, session, channel):
    video = await make_video(session, channel)

    first = await view(client, video.id, agent="Browser A")
    second = await view(client, video.id, agent="Browser B")

    assert first.json() == {"view_count": 1, "counted": True}
    assert second.json() == {"view_count": 2, "counted": True}


async def test_videos_count_separately(client, session, channel):
    one = await make_video(session, channel, "aaaaaaaaaaa")
    two = await make_video(session, channel, "bbbbbbbbbbb")

    await view(client, one.id)
    response = await view(client, two.id)

    assert response.json() == {"view_count": 1, "counted": True}
    assert await stored_count(client, one.id) == 1


async def test_popular_feed_follows_view_counts(client, session, channel):
    quiet = await make_video(session, channel, "aaaaaaaaaaa")
    watched = await make_video(session, channel, "bbbbbbbbbbb")
    await view(client, watched.id)

    items = (await client.get("/api/v1/videos")).json()["items"]
    assert [item["id"] for item in items] == [watched.id, quiet.id]


async def test_unknown_video_is_404(client):
    response = await view(client, 999999)
    assert response.status_code == 404


async def test_video_of_unapproved_channel_is_404_and_not_counted(client, session):
    pending = await make_channel(session, "pending", approved=False)
    video = await make_video(session, pending)

    response = await view(client, video.id)

    assert response.status_code == 404
    assert await session.scalar(select(func.count()).select_from(VideoView)) == 0
    assert await session.scalar(select(Video.view_count).where(Video.id == video.id)) == 0


async def test_raw_ip_is_never_stored(client, session, channel):
    video = await make_video(session, channel)
    await view(client, video.id, agent="Browser A")

    stored = await session.scalar(select(VideoView.viewer_hash))
    assert len(stored) == 64 and all(c in "0123456789abcdef" for c in stored)
    assert IP not in stored and "Browser A" not in stored


async def test_forwarded_header_is_ignored_by_default(client, session, channel):
    video = await make_video(session, channel)

    await view(client, video.id, **{"X-Forwarded-For": "203.0.113.1"})
    response = await view(client, video.id, **{"X-Forwarded-For": "203.0.113.2"})

    # Same connection, same browser: a made-up header must not mint a new viewer.
    assert response.json() == {"view_count": 1, "counted": False}


async def test_forwarded_header_identifies_viewers_behind_trusted_proxy(
    client, session, channel, monkeypatch
):
    monkeypatch.setattr(settings, "trusted_proxy", True)
    video = await make_video(session, channel)

    first = await view(client, video.id, **{"X-Forwarded-For": "203.0.113.1"})
    second = await view(client, video.id, **{"X-Forwarded-For": "203.0.113.2, 10.0.0.1"})
    repeat = await view(client, video.id, **{"X-Forwarded-For": "203.0.113.2"})

    assert first.json()["counted"] is True
    assert second.json() == {"view_count": 2, "counted": True}
    assert repeat.json() == {"view_count": 2, "counted": False}
