"""sitemap.xml and robots.txt: how search engines find the public pages."""

from datetime import datetime
from xml.sax.saxutils import escape

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Project, Video
from app.services.pages import public_url

# One sitemap file may hold at most 50,000 addresses. Stopping below that
# keeps the file valid; a bigger site needs several files and an index.
MAX_URLS = 45_000

# Parts of the site that are private or not pages at all.
DISALLOWED = ["/api/", "/studio", "/admin", "/subscriptions"]


def _entry(path: str, last_modified: datetime | None = None) -> str:
    lastmod = f"<lastmod>{last_modified.date().isoformat()}</lastmod>" if last_modified else ""
    return f"  <url><loc>{escape(public_url(path))}</loc>{lastmod}</url>"


async def build_sitemap(session: AsyncSession) -> str:
    """The home page plus every approved channel, its projects and videos."""
    entries = [_entry("/")]

    # The creation date is the best "last modified" we have: nothing
    # records later edits.
    channel_rows = await session.execute(
        select(Channel.slug, Channel.created_at).where(Channel.is_approved).order_by(Channel.id)
    )
    entries += [_entry(f"/c/{slug}", created) for slug, created in channel_rows]

    project_rows = await session.execute(
        select(Channel.slug, Project.slug, Project.created_at)
        .join(Channel, Channel.id == Project.channel_id)
        .where(Channel.is_approved)
        .order_by(Project.id)
    )
    entries += [_entry(f"/c/{channel}/{slug}", created) for channel, slug, created in project_rows]

    video_rows = await session.execute(
        select(Video.id, Video.published_at)
        .join(Channel, Channel.id == Video.channel_id)
        .where(Channel.is_approved)
        .order_by(Video.id.desc())  # newest first, so new videos survive the cap
        .limit(MAX_URLS)
    )
    entries += [_entry(f"/watch/{video_id}", published) for video_id, published in video_rows]

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries[:MAX_URLS])
        + "\n</urlset>\n"
    )


def build_robots() -> str:
    lines = ["User-agent: *"]
    lines += [f"Disallow: {path}" for path in DISALLOWED]
    lines += ["", f"Sitemap: {public_url('/sitemap.xml')}", ""]
    return "\n".join(lines)
