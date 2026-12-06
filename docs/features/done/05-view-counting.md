# Feature 05 — View counting

## Goal
A view is recorded when a visitor starts playing a video on iReally, at most once per viewer per video per 24 hours, and the counts shown on the site reflect it.

## Scope
Backend (`backend/`)
- `POST /api/v1/videos/{id}/view` — records a view and returns `{"view_count": <current count>, "counted": true|false}`. 404 for an unknown video or one from an unapproved channel.
- `app/services/views.py`:
  - `viewer_hash` = SHA-256 of a secret salt + client IP + User-Agent (there are no logged-in users yet; the plan's "user id" case arrives with feature 07).
  - If a `video_views` row exists for this video and hash in the last 24 hours, do nothing (`counted: false`).
  - Otherwise insert the `video_views` row and increment `videos.view_count` in the same transaction, using an atomic `UPDATE ... SET view_count = view_count + 1` (never read-then-write).
  - Two simultaneous requests from the same viewer must not both count.
- Client IP: taken from the connection; when `TRUSTED_PROXY=true`, from the first address in `X-Forwarded-For` instead (needed behind Caddy in feature 06). Off by default so the header cannot be spoofed in other setups.
- New settings `VIEW_HASH_SALT` and `TRUSTED_PROXY`, added to `.env.example`.
- Migration: index on `video_views (video_id, viewer_hash, created_at)` for the dedupe lookup.
- Tests: first view counts; repeat within 24h does not; repeat after 24h does; different viewers both count; different videos count separately; unknown and unapproved videos are 404; the raw IP is never stored.

Web (`web/`)
- `src/api/videos.ts`: `recordView(id)` (add a `post()` helper to `client.ts`).
- Watch page: load the player through the YouTube IFrame Player API so playback start can be detected; call `recordView` once per page visit when the video first starts playing, then show the returned count.
- A failed view request is ignored silently — it must never interrupt playback or show an error.

## Out of scope
Logged-in viewer identity, bot filtering, rate limiting, analytics or per-day charts, time-decayed ranking, cleaning up old `video_views` rows.

## Acceptance checks
- Opening a watch page does not change the count; pressing play raises it by one and the page shows the new number.
- Reloading and playing again within 24 hours does not raise it; a request with a different User-Agent does.
- 20 parallel `POST /videos/{id}/view` requests from one viewer raise the count by exactly one.
- The home feed's Popular order reflects the new counts.
- `make test` and `make lint` pass; `npm run build` succeeds.
