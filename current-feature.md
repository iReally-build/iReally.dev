# Feature 07 — GitHub login

## Goal
A developer can sign in with GitHub on the website; the API knows who is calling through its own JWTs.

## Owner prerequisite (before starting)
Create two GitHub OAuth Apps (Settings → Developer settings → OAuth Apps) and put each app's
client id and secret in the matching env file:
- Development — callback `http://localhost:8000/api/v1/auth/github/callback` → `.env`
- Production — callback `https://ireally.dev/api/v1/auth/github/callback` → `deploy/.env.prod` on the Droplet

## Scope
Backend (`backend/`)
- Settings: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `JWT_SECRET` (all required), added to `.env.example`, `deploy/.env.prod.example`, `deploy/docker-compose.prod.yml` and the `prod-local` target. New dependency: `pyjwt`.
- `GET /api/v1/auth/github/login` — redirects to GitHub's authorize page (scope `read:user`) with a random `state`, also stored in a short-lived HttpOnly cookie.
- `GET /api/v1/auth/github/callback` — rejects a missing or mismatched `state`; exchanges the code; fetches the GitHub profile; finds the user by `github_id` or creates one (username, display name, avatar). A user created earlier by the CLI (no `github_id`) with the same username is linked instead of duplicated, which is how the owner claims the existing channel. Profile fields are refreshed on every login. Then sets the refresh cookie and redirects to `WEB_ORIGIN`.
- Tokens (`app/services/tokens.py`): access JWT, 15 minutes, sent as `Authorization: Bearer`; refresh JWT, 30 days, in an HttpOnly, SameSite=Lax cookie limited to the `/api/v1/auth` path (and Secure when `WEB_ORIGIN` is https). The two token types are not interchangeable.
- `POST /api/v1/auth/refresh` — reads the refresh cookie, returns `{"access_token": ...}`; 401 without a valid cookie.
- `POST /api/v1/auth/logout` — clears the refresh cookie.
- `GET /api/v1/me` — the signed-in user (id, username, display name, avatar, is_admin, and their channel's slug if they have one); 401 otherwise.
- Dependencies `current_user` (401 if missing or invalid) and `optional_user` for later features.
- `POST /videos/{id}/view` uses the user id as the viewer identity when signed in (the plan's "user id" case); anonymous viewers keep the salted hash.
- Tests with GitHub's two HTTP calls mocked: new user, returning user, CLI-user linking, bad state, refresh, logout, `/me` with a valid / expired / missing / wrong-type token, and signed-in view dedupe.

Web (`web/`)
- `src/api/auth.ts` and client changes: keep the access token in memory only; on page load try `refresh` once; when a request gets 401, refresh once and retry; requests to the auth routes send cookies.
- Header: "Sign in with GitHub" (a link to the login route) when signed out; avatar, username and "Sign out" when signed in.
- A `useCurrentUser` hook for later features.

Docs
- `docs/deploy.md`: the OAuth App step and the three new variables.

## Out of scope
Likes, subscriptions, studio, admin pages, email, other login providers, refresh-token rotation or a server-side revocation list, the mobile login flow.

## Acceptance checks
- Signing in locally with a real GitHub account returns to the site signed in (avatar and username in the header); a page reload keeps the session; "Sign out" ends it and a reload stays signed out.
- A first login as the GitHub user whose username matches the CLI-created owner results in one user row, now with `github_id`, still owning the channel.
- `curl /api/v1/me` returns 401 without a token and the user with one; a tampered token is rejected.
- Opening the callback URL with a wrong `state` signs nobody in.
- `make test`, `make lint` and `npm run build` pass; `make prod-local` still starts.
