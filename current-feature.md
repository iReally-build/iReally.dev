# Feature 10 — Studio

## Goal
A signed-in developer can create their channel and manage its projects and videos from the website, without the CLI.

## Scope
Backend (`backend/`) — all routes require sign-in and act only on the caller's own channel
- `GET /api/v1/me/channel` — the caller's channel including `is_approved` (404 if they have none), so the Studio can show a pending channel that the public routes hide.
- `POST /api/v1/me/channel` — create it (`slug`, `name`, optional `bio`, `avatar_url`). One channel per user (409 for a second). New channels start with `is_approved = false`; they and their videos stay hidden from every public route until an admin approves them (feature 11). The CLI keeps creating approved channels.
- `PATCH /api/v1/me/channel` — change `name`, `bio`, `avatar_url`. The slug cannot be changed (links would break).
- `GET /api/v1/me/projects`, `POST /api/v1/me/projects`, `PATCH /api/v1/me/projects/{slug}`, `DELETE /api/v1/me/projects/{slug}` — deleting a project keeps its videos and clears their project link.
- `GET /api/v1/me/videos?cursor=&limit=` (newest first, including videos of an unapproved channel), `POST /api/v1/me/videos` (`url`, optional `project_slug`, `episode_number`, `description`; title and thumbnail from oEmbed as the CLI does), `PATCH /api/v1/me/videos/{id}` (`title`, `description`, `project_slug`, `episode_number`), `DELETE /api/v1/me/videos/{id}`.
- Validation in Pydantic request models: slugs are 3–40 characters of lowercase letters, digits and hyphens, not starting or ending with a hyphen, and not a reserved word (`api`, `admin`, `studio`, `subscriptions`, `watch`, `c`, `me`); names 1–80 characters; descriptions and bios up to 2,000; URLs must be `http(s)`; episode numbers 1–9999.
- Acting on another user's project or video is a 404, never a 403 that confirms it exists.
- Existing service functions are reused; the CLI keeps working.
- Tests: every route's happy path; 401 signed out; 404 for other users' things; 409 for duplicate slugs, a second channel and a duplicate video; validation failures; unapproved content visible in `/me/*` but hidden publicly; project delete keeping videos.

Web (`web/`)
- `src/api/studio.ts` with one function per route; `client.ts` helpers learn to send a JSON body.
- `/studio` (sign-in prompt when signed out):
  - No channel yet: a "Create your channel" form, with the slug suggested from the name.
  - With a channel: a "Waiting for approval" notice while unapproved; sections for channel details, projects, and videos, each with add / edit / delete. Deleting asks for confirmation.
  - Adding a video takes a YouTube URL and shows the fetched title and thumbnail once saved.
- Forms show the API's validation and conflict messages next to the field or form, and disable their submit button while saving.
- Header: a "Studio" link when signed in.
- Public pages refetch after Studio changes.

## Out of scope
Admin approval and moderation (feature 11), uploading avatars (URL only), reordering videos, bulk actions, channel deletion, changing slugs, more than one channel per user, analytics.

## Acceptance checks
- A new user signs in, creates a channel in the Studio and sees "Waiting for approval"; the channel's public page is 404 and its videos are absent from the home feed.
- With an approved channel (approved by hand in the database for this check): adding a project and a video by YouTube URL makes them appear on the public channel, project and home pages; editing a title changes it there; deleting the video removes it.
- A second channel, a duplicate project slug, a duplicate video, a non-YouTube URL and a reserved slug each show a clear message in the form.
- With another user's token, `PATCH` and `DELETE` on the first user's project and video return 404 and change nothing.
- `make test`, `make lint` and `npm run build` pass; the CLI commands still work.
