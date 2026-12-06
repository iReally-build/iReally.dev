# iReally.dev

A home for build-in-public developers: channels, projects, and the long-form videos behind them.

- `backend/` — FastAPI + Postgres API
- `web/` — React (Vite + TypeScript) site
- `mobile/` — Expo (React Native) app
- `docs/plan.md` — master plan and feature roadmap
- `docs/deploy.md` — how the site is deployed, updated, backed up and rolled back
- `current-feature.md` — the feature being built right now

## Run locally

Needs: Docker, [uv](https://docs.astral.sh/uv/), Node 20.19+.

```sh
cp .env.example .env   # once; edit if port 5432 is already in use
                       # sign-in also needs a GitHub OAuth App: see the comments in .env

make db       # start Postgres 16 in Docker
make migrate  # create/update the tables (run again after pulling new migrations)
make api      # API on http://localhost:8000 (in its own terminal)
make web      # web app on http://localhost:5173 (in its own terminal)
```

Check the API: `curl localhost:8000/api/v1/health` returns `{"status":"ok","db":true}`.
The home page at http://localhost:5173 shows the video feed (empty until you add content, below).
Every API route is listed, and can be tried, at http://localhost:8000/docs.

```sh
make test   # backend tests (needs `make db`)
make lint   # ruff for the backend, oxlint for the web app, type check for the mobile app
```

## Add content (admin CLI)

Signed-in creators manage their own channel in the Studio (`/studio` on the site); a channel
created there stays hidden until it is approved. The admin CLI below creates channels that are
approved straight away.
Run these from `backend/`, with the variables from `.env` exported
(for example `set -a; source ../.env; set +a`):

```sh
uv run python -m app.cli create-channel --username dane --slug crewone2 --name "crewone2"
uv run python -m app.cli create-project --channel crewone2 --slug ireally --name "iReally.dev" \
    [--description "..."] [--url https://...] [--repo-url https://...]
uv run python -m app.cli add-video --channel crewone2 --url "https://youtu.be/<id>" \
    [--project ireally] [--episode 1]
```

`uv run python -m app.cli set-admin --username <name>` makes a user who has signed in an admin
(`--revoke` undoes it); admins review and approve channels at `/admin`.

`create-channel` creates the owner user if it does not exist, and the channel is approved straight away.
`add-video` reads the title and thumbnail from YouTube, so the video must be Public or Unlisted.

## Run the mobile app

The phone app lives in `mobile/` (Expo): feed, watch, channel and project screens, GitHub
sign-in, likes, subscriptions and the subscriptions feed.

1. Install **Expo Go** on your phone (App Store or Google Play).
2. Tell the app where the API is, in `.env`. A phone cannot reach `localhost` (that is the
   phone itself), so use one of:

   ```sh
   EXPO_PUBLIC_API_URL=https://ireally.dev/api/v1          # the live site, or
   EXPO_PUBLIC_API_URL=http://192.168.1.20:8000/api/v1     # this computer's API
   ```

   For the second, use your computer's own network address (`ipconfig getifaddr en0` on a
   Mac), keep phone and computer on the same Wi-Fi, and start the API so other devices may
   reach it: `make api API_HOST=0.0.0.0`.
3. Tell the app the website's address too, in `.env`. The Share button builds its links from
   it, and is hidden without it:

   ```sh
   EXPO_PUBLIC_SITE_URL=https://ireally.dev
   ```
4. `make mobile`, then scan the QR code it prints (iPhone: with the Camera app; Android: inside
   Expo Go). In an iOS simulator or Android emulator, press `i` or `a` instead; there
   `localhost` works (the Android emulator needs `10.0.2.2` in place of `localhost`).

Both addresses are read when the app is bundled: after changing one, stop `make mobile` and start it
again.

### Signing in from the app

Sign-in opens GitHub in the phone's browser and comes back to the app. Two things must be
right for that round trip in development:

- **The API must allow the app's return address.** Expo Go uses addresses that start with
  `exp://`, so add this line to `.env` and restart `make api`:

  ```sh
  MOBILE_REDIRECT_PREFIXES=ireally://,exp://
  ```

- **GitHub sends the browser to the callback address of the OAuth App**, which for the
  development app is `http://localhost:8000/...`. In a simulator on this computer that works.
  On a real phone `localhost` is the phone, so sign-in cannot finish there: either test
  sign-in in a simulator, or temporarily change the development OAuth App's callback to
  `http://<computer-address>:8000/api/v1/auth/github/callback` (and change it back).

Everything else in the app works on a real phone without signing in.

The app's screens use the website's paths, so links open the matching screen. In Expo Go:
`npx uri-scheme open "exp://<computer-address>:8081/--/watch/1" --ios`. A built app (not Expo
Go) answers to `ireally://watch/1`, `ireally://c/<channel>` and `ireally://c/<channel>/<project>`.

## Deploy

The live site runs on one Droplet with Docker Compose (Caddy, API, Postgres).
[docs/deploy.md](docs/deploy.md) has the one-time setup checklist and the day-to-day commands.

```sh
make prod-local                     # the production stack on this machine, at https://localhost
deploy/deploy.sh deploy@<droplet>   # ship the latest pushed main
```
