# Feature 03 — Public read API

## Goal
Anyone can read the public content over HTTP: the popular/new video feed, a video, a channel with its videos, and a project.

## Scope
Backend (`backend/`)
- `app/schemas/`: Pydantic response models for video (with its channel's slug/name/avatar and, if set, its project's slug/name), channel, project, and a paginated list (`items`, `next_cursor`).
- `app/services/`: read queries; routers stay thin.
- Routes under `/api/v1`:
  - `GET /videos?sort=popular|new&cursor=&limit=` — `popular` (default) orders by `view_count` desc then `published_at` desc; `new` by `published_at` desc. `limit` defaults to 24, max 50.
  - `GET /videos/{id}`
  - `GET /channels/{slug}`
  - `GET /channels/{slug}/videos?cursor=&limit=` — newest first.
  - `GET /channels/{slug}/projects/{project_slug}` — the project plus its videos ordered by `episode_number`, then `published_at`.
- Cursor pagination: an opaque cursor encoding the last row's sort values + id (keyset, not OFFSET), so pages stay stable while new videos arrive.
- Only content from approved channels is visible; an unapproved channel and its videos/projects return 404 and are absent from feeds.
- `ServiceError` subclasses map to HTTP responses in one place (`NotFoundError` -> 404).
- Migration adding the indexes these queries need (feed ordering, videos by channel).
- Tests for each route: ordering for both sorts, cursor paging across at least two pages without duplicates or gaps, 404s, and unapproved channels being hidden.

## Out of scope
Web changes, view counting (`POST /videos/{id}/view`), auth, likes, subscriptions, any write endpoint, search.

## Acceptance checks
- With a channel, project and a few videos added through the CLI, each route returns the expected JSON via `curl`.
- `GET /videos?limit=1` followed by its `next_cursor` walks every video exactly once, in order, for both sorts.
- An unknown id or slug returns 404 with a JSON error body; an invalid `sort` or `cursor` returns 4xx, not 500.
- `/docs` (OpenAPI) lists all five routes with typed responses.
- `make test` and `make lint` pass.
