# iReally.dev — Master Plan

## What it is
A site where developers who build in public keep their long-form videos and projects, and the
best way to send someone what you built. Dane's crewone2 series is channel #1; other developers
can open channels later.

## Decisions
| Topic | Decision | Why |
|---|---|---|
| Video hosting | YouTube embeds only; we store the YouTube ID | No storage, bandwidth, or transcoding cost. Videos can be Unlisted on YouTube and still play here. |
| Video metadata | Fetched from YouTube oEmbed when a video is added (title, thumbnail) | No API key needed |
| Views | Counted by us when playback starts on our site; one per viewer per video per 24h | Reflects iReally traffic, not YouTube's number |
| Popularity | Home feed sorted by view count, newest as tiebreak (time-decay later) | Matches "most popular first" |
| Auth | GitHub OAuth; API issues its own JWT (access + refresh) | Audience is developers; no passwords to store; same tokens work for mobile |
| Channels | One channel per user to start | Simple; can relax later |
| New creators | Channels need admin approval before going public | Keeps spam out |
| Deploy | One DigitalOcean Droplet, Docker Compose: Caddy (auto-HTTPS) + API + Postgres; web built to static files served by Caddy | Cheap, one box, easy to reason about |
| DNS | Namecheap A records for `ireally.dev` and `www` -> Droplet IP | `.dev` requires HTTPS; Caddy handles certs |
| Repo | Monorepo: `backend/`, `web/`, `mobile/` | One place, one plan |
| URLs | Existing addresses stay (`/watch/:id`, `/c/:slug`, `/c/:slug/:project`) | Links already shared keep working |
| Highlight | Optional `highlight_start_seconds` per video. A shared link carries `?from=highlight` and starts there; the plain watch page starts at 0 and offers "Jump to the highlight" | Subscribers watching a series are not dropped mid-video |
| Share buttons | `sms:`, `mailto:`, LinkedIn share URL, copy link; the phone's own share sheet where available | No third-party SDKs |
| Reactions | No account needed; fixed set of reactions plus optional note (280 chars) and name; rate-limited by the same viewer hash as views | Lowest friction for the person who received the link. Likes stay for signed-in users. |
| Notifications | Email to the creator through a transactional email service (Resend); address from GitHub login | Also the base for new-video emails later |

## Stack
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.0 async, Alembic, Postgres 16, uv, pytest, ruff
- Web: React, Vite, TypeScript, React Router, TanStack Query, Tailwind
- Mobile: Expo (React Native), TypeScript
- Local dev: Docker Compose for Postgres; API and web run natively

## Data model
- `users` — id, github_id, username, display_name, avatar_url, is_admin, created_at
- `channels` — id, owner_id -> users, slug (unique), name, bio, avatar_url, is_approved, subscriber_count, created_at
- `projects` — id, channel_id, slug, name, description, url, repo_url, created_at (unique: channel_id + slug)
- `videos` — id, channel_id, project_id (nullable), youtube_id, title, description, thumbnail_url,
  episode_number (nullable), highlight_start_seconds (nullable), view_count, like_count, published_at,
  created_at
- `likes` — user_id, video_id (composite PK)
- `subscriptions` — user_id, channel_id (composite PK)
- `video_views` — id, video_id, viewer_hash (user id, or salted hash of IP + user agent), created_at

`view_count`, `like_count`, `subscriber_count` are stored counters updated in the same transaction
as the row they count, so feeds never need COUNT queries.

## API (all under /api/v1)
- `GET /health`
- `GET /videos?sort=popular|new&cursor=` · `GET /videos/{id}` · `POST /videos/{id}/view`
- `GET /channels/{slug}` · `GET /channels/{slug}/videos` · `GET /channels/{slug}/projects/{slug}`
- `GET /auth/github/login` · `GET /auth/github/callback` · `POST /auth/refresh` · `GET /me`
- `PUT|DELETE /videos/{id}/like` · `PUT|DELETE /channels/{slug}/subscription` · `GET /me/feed`
- `POST|PATCH /me/channel` · `POST|PATCH|DELETE /me/projects` · `POST|PATCH|DELETE /me/videos`
- `GET /admin/channels?pending` · `POST /admin/channels/{id}/approve`

## Web pages
`/` popular feed · `/watch/:id` player, like, subscribe · `/c/:slug` channel · `/c/:slug/:project` project
· `/subscriptions` · `/studio` creator dashboard · `/admin`

## Roadmap
Milestone A — Dane's videos live at ireally.dev (no logins yet)
- [x] 01 Scaffold: backend skeleton + health, Postgres in Compose, Alembic, web skeleton, lint/test setup
- [x] 02 Data model: all tables, first migration, CLI to create a channel/project and add a video by YouTube URL
- [x] 03 Public read API: popular/new feed, video detail, channel, project
- [x] 04 Web public pages: home feed, watch page with YouTube embed, channel and project pages
- [x] 05 View counting: record on playback start, 24h dedupe, show counts
- [x] 06 Deploy: Dockerfiles, production Compose, Caddy, Droplet setup, Namecheap DNS, deploy script

Milestone B — Accounts and engagement
- [x] 07 GitHub login, JWT, `/me`, web sign-in
- [x] 08 Likes
- [x] 09 Subscriptions + subscriptions feed

Milestone C — Other developers
- [x] 10 Studio: create channel, manage projects, add/edit/remove videos
- [x] 11 Admin: approve channels, remove content
- [x] 12 SEO and sharing: page titles, Open Graph tags, sitemap (so LinkedIn links preview well)

Milestone D — Mobile
- [x] 13 Expo app: feed, watch, channel
- [x] 14 Mobile login, like, subscribe
- [x] 15 Previous / next episode links on the watch page (web and app)

Milestone E — Sharing
- [x] 16 Highlight: creator sets the best moment of a video in Studio; `?from=highlight` links start there; "Jump to the highlight" / "Watch from the beginning" on the watch page (web and app)
- [ ] 17 Share button on video, project and channel pages: text message, email, LinkedIn, copy link; video shares use the highlight link (web and app)
- [ ] 18 Ship Card: projects gain tagline, stack, building/shipped status; project page shows them above the episode timeline; "Mark as shipped" in Studio; project link preview uses the tagline
- [ ] 19 Ship announcement: after adding a video or marking a project shipped, Studio offers ready-to-send text for a text message, an email and a LinkedIn post
- [ ] 20 Reactions without an account: one tap plus optional note on video and project pages, rate limit, reaction inbox in Studio
- [ ] 21 Email the creator when a reaction arrives (GitHub email, Resend)

Later: generated preview images (title + stack on a card), search, tags, comments, new-video
emails, RSS, time-decayed ranking, auto-play next episode, full episode list on the watch page.
