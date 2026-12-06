# iReally.dev

A home for build-in-public developers: channels, projects, and the long-form videos behind them.

- `backend/` — FastAPI + Postgres API
- `web/` — React (Vite + TypeScript) site
- `mobile/` — Expo (React Native) app
- `docs/plan.md` — master plan and feature roadmap
- `current-feature.md` — the feature being built right now

## Run locally

Needs: Docker, [uv](https://docs.astral.sh/uv/), Node 20.19+.

```sh
cp .env.example .env   # once; edit if port 5432 is already in use

make db     # start Postgres 16 in Docker
make api    # API on http://localhost:8000 (in its own terminal)
make web    # web app on http://localhost:5173 (in its own terminal)
```

Check the API: `curl localhost:8000/api/v1/health` returns `{"status":"ok","db":true}`.
The home page at http://localhost:5173 shows the same health status.

```sh
make test   # backend tests (needs `make db`)
make lint   # ruff for the backend, oxlint for the web app
```
