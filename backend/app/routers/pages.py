"""What crawlers see: page metadata, the HTML shell with that metadata
filled in, the sitemap and robots.txt.

In production Caddy sends the public addresses here (deploy/Caddyfile):
/watch/3 is answered by /api/v1/pages/html/watch/3, and /sitemap.xml and
/robots.txt by the routes of the same name below.
"""

from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from app.routers.params import Session
from app.schemas.page import PageMetaOut
from app.services import page_html, pages, sitemap
from app.services.page_html import IndexUnavailableError

router = APIRouter(prefix="/pages", tags=["pages"])


@router.get("/meta", response_model=PageMetaOut)
async def get_meta(session: Session, path: Annotated[str, Query(max_length=300)]):
    return await pages.get_page_meta(session, path)


# HEAD too: some crawlers check a link with HEAD before fetching it.
@router.api_route("/html/{path:path}", methods=["GET", "HEAD"], response_class=HTMLResponse)
async def get_html(session: Session, path: str):
    """The website's index.html with this page's title and tags filled in."""
    try:
        index_html = await page_html.fetch_index_html()
    except IndexUnavailableError as error:
        # 503 tells Caddy to serve the plain index.html itself, so the
        # site still loads; only the page-specific tags are missing.
        return PlainTextResponse(str(error), status_code=503)
    meta = await pages.get_page_meta(session, "/" + path)
    return HTMLResponse(page_html.render_page(index_html, meta))


@router.get("/sitemap.xml")
async def get_sitemap(session: Session):
    return Response(await sitemap.build_sitemap(session), media_type="application/xml")


@router.get("/robots.txt", response_class=PlainTextResponse)
async def get_robots():
    return sitemap.build_robots()
