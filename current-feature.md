# Feature 09 — Subscriptions

## Goal
A signed-in user can subscribe to channels and see a feed of new videos from the channels they follow.

## Scope
Backend (`backend/`)
- `PUT /api/v1/channels/{slug}/subscription` and `DELETE /api/v1/channels/{slug}/subscription` — both require sign-in (401 otherwise), both are idempotent, and both return `{"subscriber_count": <current>, "subscribed": true|false}`. 404 for an unknown or unapproved channel.
- `app/services/subscriptions.py`: insert or delete the `subscriptions` row and change `channels.subscriber_count` in the same transaction with an atomic update, only when a row was really inserted or deleted (same pattern as likes). Simultaneous requests from one user must not double-count.
- Subscribing to your own channel is allowed.
- `GET /api/v1/channels/{slug}` gains `subscribed_by_me` (boolean, `false` for anonymous requests).
- `GET /api/v1/me/feed?cursor=&limit=` — requires sign-in; videos from the channels the user subscribes to, newest first, with the same page shape, cursor rules and `liked_by_me` as the other video lists. Only approved channels. An empty page (not an error) when the user follows nobody.
- `GET /api/v1/me/subscriptions` — the channels the user subscribes to (slug, name, avatar), ordered by name.
- Migration: index on `subscriptions (channel_id)` if the feed and count queries need one beyond the primary key.
- Tests: subscribe, unsubscribe, idempotency both ways, two users, 401s, 404s, `subscribed_by_me` for signed-in and anonymous requests, feed contents and order, feed paging without duplicates or gaps, feed excluding unsubscribed and unapproved channels, and the count never going below zero.

Web (`web/`)
- `src/api/channels.ts`: `subscribe(slug)`, `unsubscribe(slug)`; `src/api/me.ts`: `listFeed(cursor)`, `listSubscriptions()`. The `Channel` type gains `subscribed_by_me`.
- Channel page: a Subscribe / Subscribed button next to the channel name with the subscriber count, optimistic like the like button. Signed-out visitors clicking it are taken to sign in.
- Watch page: the same button next to the channel name.
- New page `/subscriptions`: the feed as a video grid with "Load more"; an explanatory empty state when the user follows nobody; a sign-in prompt when signed out.
- Header: a "Subscriptions" link, shown only when signed in.
- The feed is refetched after subscribing or unsubscribing.

## Out of scope
Notifications or emails for new videos, a public list of a channel's subscribers, subscriber counts on video cards, recommendations, RSS.

## Acceptance checks
- Signed in: clicking Subscribe on a channel page raises the count by one and changes the button; a reload keeps both; clicking again reverses it.
- `/subscriptions` lists only videos from subscribed channels, newest first, and "Load more" pages through all of them; after unsubscribing they disappear.
- `curl -X PUT` twice with the same token leaves `subscriber_count` at 1; `DELETE` twice leaves it at 0; 20 parallel `PUT` requests raise it by exactly one.
- Without a token the two subscription routes and both `/me` routes return 401; the web button leads to sign-in and `/subscriptions` shows the sign-in prompt.
- `make test`, `make lint` and `npm run build` pass.
