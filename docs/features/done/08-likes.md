# Feature 08 — Likes

## Goal
A signed-in user can like and unlike a video; everyone sees the like count.

## Scope
Backend (`backend/`)
- `PUT /api/v1/videos/{id}/like` and `DELETE /api/v1/videos/{id}/like` — both require sign-in (401 otherwise) and both return `{"like_count": <current>, "liked": true|false}`. 404 for an unknown video or one from an unapproved channel.
- Both are idempotent: liking twice leaves one like and the count unchanged; unliking something not liked is not an error.
- `app/services/likes.py`: insert or delete the `likes` row and change `videos.like_count` in the same transaction with an atomic `UPDATE ... SET like_count = like_count ± 1`, only when a row was really inserted or deleted (`INSERT ... ON CONFLICT DO NOTHING`, `DELETE ... RETURNING`). Simultaneous requests from one user must not double-count.
- Video responses gain `liked_by_me` (boolean): `GET /videos/{id}` and every video list. It is `false` for anonymous requests. Lists compute it with one extra query for the page, not one per video.
- Tests: like, unlike, idempotency both ways, two users, 401 when signed out, 404s, `liked_by_me` on the detail and list routes for signed-in and anonymous requests, and the count never going below zero.

Web (`web/`)
- `src/api/videos.ts`: `likeVideo(id)`, `unlikeVideo(id)`; add `put()` and `del()` helpers to `client.ts`. The `Video` type gains `liked_by_me`.
- Watch page: a like button showing the count, filled when `liked_by_me`. Clicking toggles it with an optimistic update (the count changes immediately and rolls back if the request fails).
- Signed-out visitors see the count; clicking the button takes them to sign in.
- Video queries are refetched after sign-in and sign-out so `liked_by_me` is right for the current user.

## Out of scope
A "liked videos" page, like counts on video cards, dislikes, notifications, ranking by likes, subscriptions.

## Acceptance checks
- Signed in: clicking like raises the count by one and fills the button; a reload keeps both; clicking again lowers it and empties the button.
- `curl -X PUT` twice with the same token leaves `like_count` at 1; `DELETE` twice leaves it at 0.
- 20 parallel `PUT` requests from one user raise the count by exactly one.
- Without a token both routes return 401, and the web button leads to sign-in.
- A second user sees the first user's like in the count but an unfilled button.
- `make test`, `make lint` and `npm run build` pass.
