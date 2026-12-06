# Feature 11 — Admin

## Goal
An admin can approve new channels and remove content that should not be on the site.

## Scope
Backend (`backend/`)
- CLI: `set-admin --username <name> [--revoke]` to make a user an admin (the only way to become one).
- Dependency `AdminUser`: 401 when signed out, 403 for a signed-in user who is not an admin.
- Routes under `/api/v1/admin`, all admin-only:
  - `GET /admin/channels?status=pending|approved|all&cursor=&limit=` — channels with owner username, video count and creation date; pending first is the default view (oldest first, so the queue is fair).
  - `GET /admin/channels/{id}` — one channel with its projects and videos, visible even when unapproved, so it can be reviewed before approval.
  - `POST /admin/channels/{id}/approve` and `POST /admin/channels/{id}/unapprove` — idempotent; unapproving hides the channel and its videos again without deleting anything.
  - `DELETE /admin/channels/{id}` — removes the channel with its projects, videos, likes, views and subscriptions. The owner's user account stays.
  - `DELETE /admin/videos/{id}` — removes one video from any channel.
- Channels are addressed by id here because unapproved slugs are not public.
- Every admin write is recorded in a new `admin_actions` table (admin user id, action, target type and id, a short description such as the channel slug or video title, created_at) in the same transaction — Alembic migration. `GET /admin/actions?cursor=&limit=` lists them, newest first.
- Tests: each route's happy path; 401 and 403 on every route; approve making a channel and its videos public and unapprove hiding them; deletes cascading; subscriber and like data removed with their channel/video; audit rows written; idempotent approve.

Web (`web/`)
- `src/api/admin.ts` with one function per route.
- `/admin` (visible only to admins; everyone else sees "Not found"):
  - Tabs: Pending (with a count), Approved, Activity.
  - Pending and Approved list channels with owner, video count and date; each row opens a review view showing the channel's details, projects and videos with links to the videos on YouTube.
  - Approve / Unapprove buttons; "Delete channel" and per-video "Remove" behind a confirmation that names what will be deleted.
  - Activity shows the audit log.
- Header: an "Admin" link when the signed-in user is an admin.
- The Studio's "Waiting for approval" notice disappears on the creator's next visit after approval.

Docs
- `docs/deploy.md`: how to make yourself an admin on the Droplet.

## Out of scope
Notifying creators by email, rejection reasons shown to creators, banning users, editing other people's content, reports from viewers, multiple admin roles.

## Acceptance checks
- `set-admin` makes a user an admin; `/admin` then loads for them and shows "Not found" for a normal signed-in user and for a visitor; every admin route returns 403 with a normal user's token and 401 without one.
- A channel created in the Studio appears under Pending; after Approve, its public page and its videos on the home feed are visible; after Unapprove they are hidden again.
- Removing a video takes it off every public page; deleting a channel removes its videos from the feed and its page returns "Not found", while its owner can still sign in and create a new channel.
- Each of those actions appears in Activity with who did it and when.
- `make test`, `make lint` and `npm run build` pass.
