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
make lint   # ruff for the backend, oxlint for the web app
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

## Deploy

The live site runs on one Droplet with Docker Compose (Caddy, API, Postgres).
[docs/deploy.md](docs/deploy.md) has the one-time setup checklist and the day-to-day commands.

```sh
make prod-local                     # the production stack on this machine, at https://localhost
deploy/deploy.sh deploy@<droplet>   # ship the latest pushed main
```
