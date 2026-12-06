from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import Project
from app.services.channels import get_channel_by_slug, get_public_channel
from app.services.errors import ConflictError, NotFoundError


async def get_project_by_slug(session: AsyncSession, channel_id: int, slug: str) -> Project:
    project = await session.scalar(
        select(Project).where(Project.channel_id == channel_id, Project.slug == slug)
    )
    if project is None:
        raise NotFoundError(f"No project with slug '{slug}' in this channel")
    return project


async def get_public_project(session: AsyncSession, channel_slug: str, slug: str) -> Project:
    """A project of an approved channel, with its channel loaded."""
    channel = await get_public_channel(session, channel_slug)
    project = await session.scalar(
        select(Project)
        .where(Project.channel_id == channel.id, Project.slug == slug)
        .options(joinedload(Project.channel))
    )
    if project is None:
        raise NotFoundError(f"No project with slug '{slug}' in channel '{channel_slug}'")
    return project


async def create_project(
    session: AsyncSession,
    *,
    channel_slug: str,
    slug: str,
    name: str,
    description: str | None = None,
    url: str | None = None,
    repo_url: str | None = None,
) -> Project:
    channel = await get_channel_by_slug(session, channel_slug)
    existing = await session.scalar(
        select(Project).where(Project.channel_id == channel.id, Project.slug == slug)
    )
    if existing:
        raise ConflictError(f"Channel '{channel_slug}' already has a project '{slug}'")

    project = Project(
        channel_id=channel.id,
        slug=slug,
        name=name,
        description=description,
        url=url,
        repo_url=repo_url,
    )
    session.add(project)
    await session.flush()
    return project
