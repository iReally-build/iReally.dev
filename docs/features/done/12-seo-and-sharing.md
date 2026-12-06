# Feature 12 — SEO and sharing

## Goal
A link to a video, channel or project shared on LinkedIn (or anywhere else) shows the right title, description and image, and search engines can find every public page.

## The problem to solve
The site is a single-page app: every address returns the same `index.html`, and the real title appears only after JavaScript runs. LinkedIn's and most other link-preview crawlers do not run JavaScript, so today every shared link looks the same. The tags must be in the HTML the server sends.

## Scope
Backend (`backend/`)
- `app/services/pages.py`: for a public path, return its page metadata — title, description, image, canonical URL, Open Graph type:
  - `/watch/{id}` — the video title; description from the video's description, else "<channel name> on iReally.dev"; image = the video thumbnail; type `video.other`.
  - `/c/{slug}` — channel name, bio, avatar.
  - `/c/{slug}/{project}` — project name and description; image = the newest video's thumbnail.
  - `/` — site name and tagline.
  - Anything unknown, unapproved, or not public gets the site defaults and a `noindex` robots tag. Never a 500.
- `GET /api/v1/pages/meta?path=` returns that metadata as JSON (used by the HTML route below and testable on its own).
- An HTML route that returns the site's `index.html` with `<title>`, `meta description`, `link rel=canonical`, `og:title`, `og:description`, `og:image`, `og:url`, `og:type`, `og:site_name` and `twitter:card` filled in. Every value is HTML-escaped: titles and bios are typed by creators.
- `GET /sitemap.xml` — the home page plus every approved channel, its projects and its videos, with `lastmod`; `GET /robots.txt` — allows everything except `/api/`, `/studio`, `/admin`, `/subscriptions`, and points to the sitemap.
- Public URLs are built from `WEB_ORIGIN`.
- Tests: metadata for each page type; unknown, unapproved and malformed paths; escaping of `<script>` and quotes in titles; sitemap contents (approved only) and valid XML; robots.txt.

Deploy (`deploy/`)
- Caddy sends `/`, `/watch/*`, `/c/*`, `/sitemap.xml` and `/robots.txt` to the API's HTML routes; `/assets/*` and other static files are still served directly. If the API is down, Caddy falls back to the static `index.html` so the site still loads.
- The API gets the built `index.html` in a way that survives a deploy with new asset hashes (for example by fetching it from the Caddy container and caching it briefly); document the choice in `docs/deploy.md`.

Web (`web/`)
- `index.html`: default description and Open Graph tags for the site, and a marker the API replaces.
- `useDocumentTitle` stays for in-app navigation; no visible change.
- A site image for the default `og:image` (simple wordmark, 1200×630) in `web/public/`.

## Out of scope
Server-side rendering of page content, structured data (JSON-LD), per-page social images generated on the fly, analytics, RSS, AMP.

## Acceptance checks
- `curl https://localhost/watch/<id>` (in `make prod-local`, no JavaScript involved) returns HTML whose `<title>` and `og:*` tags carry that video's title, thumbnail and URL; the same for a channel and a project page.
- A video whose title contains `"><script>alert(1)</script>` produces escaped tags and no executable script.
- An unknown path and an unapproved channel's path return the site defaults with `noindex`, and still load the app.
- `/sitemap.xml` is valid XML listing only approved content; `/robots.txt` points to it.
- Stopping the API container still serves the site shell at `/`.
- After deploying: LinkedIn's Post Inspector shows the correct preview for a video link (owner check).
- `make test`, `make lint` and `npm run build` pass.
