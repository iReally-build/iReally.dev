import xml.etree.ElementTree as ET
from datetime import UTC, datetime

import pytest

from app.models import Channel, Project, User, Video
from app.services import page_html
from app.services.page_html import IndexUnavailableError, render_page
from app.services.pages import TAGLINE, PageMeta

ORIGIN = "https://ireally.test"
DEFAULT_IMAGE = f"{ORIGIN}/og-image.png"
INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <!-- page-meta:start -->
    <title>iReally.dev</title>
    <meta name="description" content="Default" />
    <!-- page-meta:end -->
    <script type="module" src="/assets/index-abc123.js"></script>
  </head>
  <body><div id="root"></div></body>
</html>
"""


@pytest.fixture(autouse=True)
def site(monkeypatch):
    """A fixed public origin, and an index.html that needs no web server."""
    monkeypatch.setattr("app.config.settings.web_origin", ORIGIN)

    async def fake_index() -> str:
        return INDEX_HTML

    monkeypatch.setattr(page_html, "fetch_index_html", fake_index)


class Seed:
    def __init__(self, session):
        self.session = session
        self.count = 0

    async def add(self, row):
        self.session.add(row)
        await self.session.flush()
        return row

    async def channel(self, slug="crewone2", approved=True, **fields) -> Channel:
        user = await self.add(User(username=f"owner-of-{slug}"))
        return await self.add(
            Channel(owner_id=user.id, slug=slug, name="Crew One", is_approved=approved, **fields)
        )

    async def project(self, channel, slug="ireally", **fields) -> Project:
        return await self.add(Project(channel_id=channel.id, slug=slug, name="iReally", **fields))

    async def video(self, channel, **fields) -> Video:
        self.count += 1
        fields.setdefault("title", f"Video {self.count}")
        return await self.add(
            Video(channel_id=channel.id, youtube_id=f"video{self.count:06d}", **fields)
        )


@pytest.fixture
def seed(session) -> Seed:
    return Seed(session)


async def meta(client, path) -> dict:
    response = await client.get("/api/v1/pages/meta", params={"path": path})
    assert response.status_code == 200, response.text
    return response.json()


DEFAULTS = {
    "title": "iReally.dev",
    "description": TAGLINE,
    "image": DEFAULT_IMAGE,
    "url": None,
    "type": "website",
    "index": False,
}

# --- metadata ----------------------------------------------------------------


async def test_home_page_meta(client):
    assert await meta(client, "/") == DEFAULTS | {"url": f"{ORIGIN}/", "index": True}


async def test_video_meta(client, seed):
    channel = await seed.channel()
    video = await seed.video(
        channel,
        title="Building the feed",
        description="Line one.\n\n  Line two.",
        thumbnail_url="https://i.ytimg.com/vi/abc/hqdefault.jpg",
    )

    assert await meta(client, f"/watch/{video.id}") == {
        "title": "Building the feed",
        "description": "Line one. Line two.",
        "image": "https://i.ytimg.com/vi/abc/hqdefault.jpg",
        "url": f"{ORIGIN}/watch/{video.id}",
        "type": "video.other",
        "index": True,
    }
    # A trailing slash is the same page, with the same canonical address.
    assert (await meta(client, f"/watch/{video.id}/"))["url"] == f"{ORIGIN}/watch/{video.id}"


async def test_video_meta_falls_back_when_fields_are_empty(client, seed):
    video = await seed.video(await seed.channel())

    result = await meta(client, f"/watch/{video.id}")

    assert result["description"] == "Crew One on iReally.dev"
    assert result["image"] == DEFAULT_IMAGE


async def test_long_descriptions_are_cut(client, seed):
    video = await seed.video(await seed.channel(), description="word " * 100)

    description = (await meta(client, f"/watch/{video.id}"))["description"]

    assert len(description) <= 200
    assert description.endswith("…")


async def test_channel_meta(client, seed):
    await seed.channel(bio="We build things.", avatar_url="https://img.test/a.png")
    await seed.channel(slug="plain")

    assert await meta(client, "/c/crewone2") == {
        "title": "Crew One",
        "description": "We build things.",
        "image": "https://img.test/a.png",
        "url": f"{ORIGIN}/c/crewone2",
        "type": "website",
        "index": True,
    }
    plain = await meta(client, "/c/plain")
    assert plain["description"] == "Crew One on iReally.dev"
    assert plain["image"] == DEFAULT_IMAGE


async def test_project_meta_uses_the_newest_video_thumbnail(client, seed):
    channel = await seed.channel()
    project = await seed.project(channel, description="A video site.")
    for day, thumbnail in ((1, "https://img.test/old.jpg"), (3, "https://img.test/new.jpg")):
        await seed.video(
            channel,
            project_id=project.id,
            thumbnail_url=thumbnail,
            published_at=datetime(2026, 1, day, tzinfo=UTC),
        )
    # Newer still, but in no project: must not be used.
    await seed.video(channel, thumbnail_url="https://img.test/other.jpg")
    empty = await seed.project(channel, slug="empty")

    assert await meta(client, "/c/crewone2/ireally") == {
        "title": "iReally",
        "description": "A video site.",
        "image": "https://img.test/new.jpg",
        "url": f"{ORIGIN}/c/crewone2/ireally",
        "type": "website",
        "index": True,
    }
    bare = await meta(client, f"/c/crewone2/{empty.slug}")
    assert bare["description"] == "A project by Crew One on iReally.dev"
    assert bare["image"] == DEFAULT_IMAGE


async def test_unapproved_content_gets_the_defaults(client, seed):
    hidden = await seed.channel(slug="hidden", approved=False, bio="Secret")
    project = await seed.project(hidden)
    video = await seed.video(hidden, title="Secret video", project_id=project.id)

    for path in ("/c/hidden", "/c/hidden/ireally", f"/watch/{video.id}"):
        assert await meta(client, path) == DEFAULTS, path


@pytest.mark.parametrize(
    "path",
    [
        "/watch/999999",
        "/watch/0",
        "/watch/-1",
        "/watch/abc",
        "/watch/١٢٣",  # digits, but not ASCII ones
        "/watch/99999999999999999999",
        "/watch/1/extra",
        "/watch",
        "/c",
        "/c/nope",
        "/c/crewone2/nope",
        "/c/crewone2/ireally/extra",
        "/c/UPPER",
        "/c/bad slug",
        "/c/nul\x00byte",
        "/c/" + "a" * 200,
        "/studio",
        "/admin",
        "/something/else",
        "",
        "no-leading-slash",
        "//",
        "/../../etc/passwd",
        "/c/<script>",
    ],
)
async def test_unknown_and_malformed_paths_get_the_defaults(client, seed, path):
    channel = await seed.channel()
    await seed.project(channel)
    result = await meta(client, path)
    expected = DEFAULTS | ({"url": f"{ORIGIN}/", "index": True} if path in ("", "//") else {})
    assert result == expected


async def test_meta_rejects_a_very_long_path(client):
    response = await client.get("/api/v1/pages/meta", params={"path": "/" + "a" * 400})
    assert response.status_code == 422


# --- HTML --------------------------------------------------------------------


async def test_html_has_the_videos_tags_and_keeps_the_app(client, seed):
    video = await seed.video(
        await seed.channel(),
        title="Building the feed",
        thumbnail_url="https://i.ytimg.com/vi/abc/hqdefault.jpg",
    )

    response = await client.get(f"/api/v1/pages/html/watch/{video.id}")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    url = f"{ORIGIN}/watch/{video.id}"
    for expected in (
        "<title>Building the feed · iReally.dev</title>",
        '<meta name="description" content="Crew One on iReally.dev" />',
        f'<link rel="canonical" href="{url}" />',
        '<meta property="og:title" content="Building the feed" />',
        '<meta property="og:description" content="Crew One on iReally.dev" />',
        '<meta property="og:image" content="https://i.ytimg.com/vi/abc/hqdefault.jpg" />',
        f'<meta property="og:url" content="{url}" />',
        '<meta property="og:type" content="video.other" />',
        '<meta property="og:site_name" content="iReally.dev" />',
        '<meta name="twitter:card" content="summary_large_image" />',
    ):
        assert expected in html, expected
    assert "noindex" not in html
    # The defaults are gone, the rest of the page is untouched.
    assert html.count("<title>") == 1
    assert 'content="Default"' not in html
    assert '<script type="module" src="/assets/index-abc123.js"></script>' in html
    assert '<div id="root"></div>' in html


async def test_html_for_the_home_page(client):
    response = await client.get("/api/v1/pages/html/")

    assert "<title>iReally.dev</title>" in response.text
    assert f'<link rel="canonical" href="{ORIGIN}/" />' in response.text
    assert "noindex" not in response.text


@pytest.mark.parametrize("path", ["c/hidden", "c/nope", "watch/999999", "anything/else"])
async def test_html_for_unknown_pages_is_the_default_shell_with_noindex(client, seed, path):
    await seed.channel(slug="hidden", approved=False)

    response = await client.get(f"/api/v1/pages/html/{path}")

    assert response.status_code == 200
    html = response.text
    assert "<title>iReally.dev</title>" in html
    assert '<meta name="robots" content="noindex" />' in html
    assert "canonical" not in html and "og:url" not in html
    assert '<div id="root"></div>' in html  # the app still loads


async def test_creator_text_is_escaped(client, seed):
    attack = '"><script>alert(1)</script>'
    channel = await seed.channel("evil", bio=f"bio {attack} & 'more'")
    video = await seed.video(channel, title=attack, description=f"</title>{attack}")

    watch = (await client.get(f"/api/v1/pages/html/watch/{video.id}")).text
    channel_page = (await client.get("/api/v1/pages/html/c/evil")).text

    for html in (watch, channel_page):
        # The only script tag is the app's own; the attack is plain text.
        assert html.count("<script") == 1
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
        assert html.count("<title>") == 1 and html.count("</title>") == 1
    assert '<meta property="og:title" content="&quot;&gt;&lt;script&gt;alert(1)' in watch
    assert (
        "bio &quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt; &amp; &#x27;more&#x27;" in channel_page
    )


def test_render_treats_backslashes_and_group_references_as_text():
    page = PageMeta(title=r"C:\new \1 \g<0>", description="d", image="i", url=None)

    assert r"<title>C:\new \1 \g&lt;0&gt; · iReally.dev</title>" in render_page(INDEX_HTML, page)


def test_render_leaves_html_without_markers_unchanged():
    html = "<html><head><title>Other</title></head></html>"

    assert render_page(html, PageMeta(title="T", description="d", image="i", url=None)) == html


async def test_html_answers_head_requests(client):
    response = await client.head("/api/v1/pages/html/")
    assert response.status_code == 200


async def test_html_is_503_when_index_html_cannot_be_fetched(client, monkeypatch):
    async def broken() -> str:
        raise IndexUnavailableError("Could not fetch index.html")

    monkeypatch.setattr(page_html, "fetch_index_html", broken)

    assert (await client.get("/api/v1/pages/html/")).status_code == 503


async def test_fetch_index_html_needs_the_setting(monkeypatch):
    monkeypatch.undo()  # the real fetch_index_html, not the fake
    monkeypatch.setattr("app.config.settings.index_html_url", None)

    with pytest.raises(IndexUnavailableError):
        await page_html.fetch_index_html()


# --- sitemap and robots.txt --------------------------------------------------


async def test_sitemap_lists_only_approved_content_and_is_valid_xml(client, seed):
    live = await seed.channel()
    project = await seed.project(live)
    video = await seed.video(
        live, project_id=project.id, published_at=datetime(2026, 3, 4, 12, tzinfo=UTC)
    )
    hidden = await seed.channel(slug="hidden", approved=False)
    await seed.project(hidden, slug="secret")
    hidden_video = await seed.video(hidden)

    response = await client.get("/api/v1/pages/sitemap.xml")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/xml")
    namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    root = ET.fromstring(response.text)  # raises if the XML is not well-formed
    assert root.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset"
    entries = {
        url.findtext("s:loc", namespaces=namespace): url.findtext("s:lastmod", namespaces=namespace)
        for url in root.findall("s:url", namespace)
    }
    assert set(entries) == {
        f"{ORIGIN}/",
        f"{ORIGIN}/c/crewone2",
        f"{ORIGIN}/c/crewone2/ireally",
        f"{ORIGIN}/watch/{video.id}",
    }
    assert entries[f"{ORIGIN}/watch/{video.id}"] == "2026-03-04"
    assert entries[f"{ORIGIN}/c/crewone2"] is not None
    assert "hidden" not in response.text and "secret" not in response.text
    assert f"/watch/{hidden_video.id}<" not in response.text


async def test_empty_sitemap_is_valid(client):
    response = await client.get("/api/v1/pages/sitemap.xml")

    root = ET.fromstring(response.text)
    assert len(root) == 1  # just the home page


async def test_robots_txt(client):
    response = await client.get("/api/v1/pages/robots.txt")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    lines = response.text.splitlines()
    assert lines[0] == "User-agent: *"
    for path in ("/api/", "/studio", "/admin", "/subscriptions"):
        assert f"Disallow: {path}" in lines
    assert f"Sitemap: {ORIGIN}/sitemap.xml" in lines
    assert "Disallow: /" not in lines  # everything else is allowed
