"""Turn the website's index.html into the HTML for one specific page.

web/index.html has a block between two marker comments holding the
default <title> and meta tags. Here that block is replaced with tags
for the page being asked for.
"""

import re
from html import escape

import httpx

from app.config import settings
from app.services.errors import ServiceError
from app.services.pages import SITE_NAME, PageMeta

# Everything between these two comments in web/index.html is replaced.
MARKED_BLOCK = re.compile(r"<!-- page-meta:start -->.*?<!-- page-meta:end -->", re.DOTALL)


class IndexUnavailableError(ServiceError):
    """The website's index.html could not be fetched."""


async def fetch_index_html() -> str:
    """Get the current index.html from the web server (Caddy).

    Fetched on every request instead of cached: after a deploy, index.html
    points at new JavaScript and CSS file names, and an old copy would
    load files that no longer exist. The fetch stays inside the server.
    """
    if not settings.index_html_url:
        raise IndexUnavailableError("INDEX_HTML_URL is not set")
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(settings.index_html_url)
            response.raise_for_status()
    except httpx.HTTPError as error:
        raise IndexUnavailableError(f"Could not fetch index.html: {error}") from error
    return response.text


def _tag(name: str, attributes: dict[str, str]) -> str:
    # escape() also escapes quotes. Titles and bios are typed by creators,
    # so this is what stops them from injecting HTML into the page.
    pairs = " ".join(f'{key}="{escape(value)}"' for key, value in attributes.items())
    return f"<{name} {pairs} />"


def meta_tags(meta: PageMeta) -> str:
    """The <title> and meta tags for a page, as HTML."""
    title = SITE_NAME if meta.title == SITE_NAME else f"{meta.title} · {SITE_NAME}"
    tags = [
        f"<title>{escape(title)}</title>",
        _tag("meta", {"name": "description", "content": meta.description}),
        # Open Graph: the tags LinkedIn, Slack and others read for previews.
        _tag("meta", {"property": "og:site_name", "content": SITE_NAME}),
        _tag("meta", {"property": "og:type", "content": meta.type}),
        _tag("meta", {"property": "og:title", "content": meta.title}),
        _tag("meta", {"property": "og:description", "content": meta.description}),
        _tag("meta", {"property": "og:image", "content": meta.image}),
        _tag("meta", {"name": "twitter:card", "content": "summary_large_image"}),
    ]
    if meta.url:
        tags.append(_tag("link", {"rel": "canonical", "href": meta.url}))
        tags.append(_tag("meta", {"property": "og:url", "content": meta.url}))
    if not meta.index:
        tags.append(_tag("meta", {"name": "robots", "content": "noindex"}))
    return "\n    ".join(tags)


def render_page(index_html: str, meta: PageMeta) -> str:
    """index.html with its marked block replaced by this page's tags.

    If the markers are missing, the HTML comes back unchanged: the site
    still loads, only without page-specific tags.
    """
    tags = meta_tags(meta)
    # A function as the replacement, so backslashes in a title are not
    # read as regex group references.
    return MARKED_BLOCK.sub(lambda _: tags, index_html, count=1)
