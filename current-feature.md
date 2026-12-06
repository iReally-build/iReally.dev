# Feature 14 — Mobile login, like, subscribe

## Goal
In the phone app, a visitor can sign in with GitHub, like videos, subscribe to channels, and see their subscriptions feed, with the same account as on the website.

## The problem to solve
The website keeps its refresh token in an HttpOnly cookie, and GitHub sends the browser back to a web address. A phone app has no such cookie and is not a web address, so it needs its own way to receive and keep tokens, without weakening the website's sign-in.

## Scope
Backend (`backend/`)
- `GET /auth/github/login?client=mobile&redirect=<app address>`: starts the same GitHub flow. `redirect` must match an allow-list from a new setting `MOBILE_REDIRECT_PREFIXES` (default `ireally://`; development adds the `exp://` address Expo Go uses). Anything else is a 400.
- The GitHub callback, for a mobile sign-in, creates a one-time code (random, stored hashed, valid 60 seconds, usable once — new table `login_codes`, Alembic migration) and redirects to `<redirect>?code=...`. Tokens never appear in an address.
- `POST /auth/mobile/token {code}` → `{access_token, refresh_token}`. A used, expired or unknown code is a 400.
- `POST /auth/mobile/refresh {refresh_token}` → `{access_token}`; `POST /auth/mobile/logout` exists for symmetry and returns 204 (tokens are stateless; the app deletes its copy).
- The website's cookie flow is unchanged. The cookie routes must not accept a refresh token from a request body, and the mobile routes must not read the cookie.
- Tests: the whole mobile flow with GitHub faked; code reuse, expiry, wrong code; redirect allow-list; refresh with a valid, expired, malformed and access-type token; the web flow still passing untouched.

Mobile (`mobile/`)
- Packages: `expo-web-browser` (the sign-in sheet) and `expo-secure-store` (the phone's keychain, for the refresh token). The access token stays in memory.
- `src/api/client.ts`: sends `Authorization: Bearer` when signed in; on a 401, refreshes once and retries (same idea as the web client); `post/put/del` helpers. `src/api/auth.ts`, `me.ts`, and like/subscribe functions.
- `useCurrentUser` hook; on start the app restores the session from the stored refresh token before the first request.
- Header: "Sign in" when signed out; the username and "Sign out" when signed in.
- Watch screen: a like button with the count, optimistic like the web's. Channel screen (and the channel line on the watch screen): a Subscribe / Subscribed button with the count.
- Tapping Like or Subscribe while signed out offers to sign in, then leaves the user where they were.
- A Subscriptions screen (reachable from the home header): the feed from `GET /me/feed`, with a "Sign in to see your subscriptions" state and an empty state.
- Signing out clears the stored token and every cached answer that belongs to the account.

Docs
- `README.md`: the extra `.env` line for development, and that GitHub sign-in in Expo Go needs the `exp://` address allowed.
- `docs/deploy.md`: nothing new to configure in production unless the app scheme changes; say so.

## Out of scope
Studio and admin in the app, push notifications, Apple or Google sign-in, store builds, revoking tokens on the server (logging out everywhere), biometric lock.

## Acceptance checks
- In Expo Go against the local API: Sign in opens GitHub, returns to the app signed in, and the header shows the username; after closing and reopening the app, still signed in.
- Liking a video in the app shows on the website for the same account, and the reverse; the same for subscribing. Counts match.
- The Subscriptions screen lists videos from subscribed channels only.
- Signed out: Like and Subscribe offer sign-in; nothing is sent to the API until signed in.
- A one-time code cannot be used twice or after 60 seconds; a redirect address outside the allow-list is refused.
- Sign out returns every screen to the signed-out state; `liked_by_me` and `subscribed_by_me` no longer show.
- The website's sign-in, refresh and sign-out work exactly as before.
- `make test`, `make lint` pass.
