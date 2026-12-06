import pytest
from sqlalchemy import func, select

from app.models import User
from app.services import youtube
from app.services.channels import create_channel
from app.services.errors import ConflictError, NotFoundError
from app.services.projects import create_project
from app.services.videos import add_video

VIDEO_URL = "https://youtu.be/dQw4w9WgXcQ"


@pytest.fixture(autouse=True)
def fake_oembed(monkeypatch):
    """Replace the oEmbed call so tests never touch the network."""

    async def fetch_metadata(youtube_id: str) -> youtube.VideoMetadata:
        return youtube.VideoMetadata(
            title=f"Title of {youtube_id}",
            thumbnail_url=f"https://i.ytimg.com/vi/{youtube_id}/hqdefault.jpg",
        )

    monkeypatch.setattr(youtube, "fetch_metadata", fetch_metadata)


async def make_channel(session, username="dane", slug="crewone2"):
    return await create_channel(session, username=username, slug=slug, name="Crew One 2")


async def test_create_channel_creates_owner_and_is_approved(session):
    channel = await make_channel(session)

    owner = await session.get(User, channel.owner_id)
    assert owner.username == "dane"
    assert channel.is_approved is True
    assert channel.subscriber_count == 0


async def test_channel_slug_must_be_unique(session):
    await make_channel(session)
    with pytest.raises(ConflictError, match="already taken"):
        await make_channel(session, username="someone-else")


async def test_one_channel_per_user(session):
    await make_channel(session)
    with pytest.raises(ConflictError, match="already has a channel"):
        await make_channel(session, slug="second-channel")
    # The existing user was reused, not duplicated.
    assert await session.scalar(select(func.count()).select_from(User)) == 1


async def test_create_project(session):
    channel = await make_channel(session)
    project = await create_project(
        session, channel_slug="crewone2", slug="ireally", name="iReally", repo_url="https://x.test"
    )
    assert project.channel_id == channel.id
    assert project.repo_url == "https://x.test"


async def test_project_slug_unique_per_channel(session):
    await make_channel(session)
    await make_channel(session, username="other", slug="other")
    await create_project(session, channel_slug="crewone2", slug="ireally", name="iReally")

    with pytest.raises(ConflictError, match="already has a project"):
        await create_project(session, channel_slug="crewone2", slug="ireally", name="Again")
    # The same slug is fine in a different channel.
    await create_project(session, channel_slug="other", slug="ireally", name="Theirs")


async def test_create_project_needs_existing_channel(session):
    with pytest.raises(NotFoundError, match="No channel"):
        await create_project(session, channel_slug="missing", slug="p", name="P")


async def test_add_video_uses_oembed_metadata(session):
    await make_channel(session)
    project = await create_project(session, channel_slug="crewone2", slug="ireally", name="iReally")

    video = await add_video(
        session, channel_slug="crewone2", url=VIDEO_URL, project_slug="ireally", episode_number=3
    )

    assert video.youtube_id == "dQw4w9WgXcQ"
    assert video.title == "Title of dQw4w9WgXcQ"
    assert video.thumbnail_url.endswith("/dQw4w9WgXcQ/hqdefault.jpg")
    assert video.project_id == project.id
    assert video.episode_number == 3
    assert video.view_count == 0 and video.like_count == 0


async def test_add_video_twice_fails(session):
    await make_channel(session)
    await add_video(session, channel_slug="crewone2", url=VIDEO_URL)
    # A different URL form of the same video is still the same video.
    with pytest.raises(ConflictError, match="already has video"):
        await add_video(
            session, channel_slug="crewone2", url="https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        )


async def test_add_video_needs_existing_project(session):
    await make_channel(session)
    with pytest.raises(NotFoundError, match="No project"):
        await add_video(session, channel_slug="crewone2", url=VIDEO_URL, project_slug="missing")
