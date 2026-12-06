# Feature 01 — Scaffold

## Goal
A running, empty skeleton: API answers a health check backed by Postgres, web app loads and shows that health status.

## Scope
Backend (`backend/`)
- uv project, Python 3.12. Dependencies: fastapi, uvicorn, sqlalchemy[asyncio], asyncpg, alembic, pydantic-settings. Dev: pytest, pytest-asyncio, httpx, ruff.
- `app/config.py` (settings from env), `app/db.py` (async engine + session dependency), `app/main.py` (app, CORS for the web dev origin, `/api/v1` router).
- `GET /api/v1/health` returns `{"status": "ok", "db": true}` after running `SELECT 1`.
- Alembic initialised for async, pointed at settings; no tables yet.
- One pytest test for the health endpoint.

Infra (repo root)
- `docker-compose.yml` with Postgres 16 only (named volume, port 5432).
- `.env.example` with `DATABASE_URL` and `WEB_ORIGIN`.
- `Makefile`: `db`, `api`, `web`, `test`, `lint`.

Web (`web/`)
- Vite + React + TypeScript, React Router, TanStack Query, Tailwind.
- `src/api/client.ts` with a small `get()` helper using `VITE_API_URL`.
- Home page shows "iReally.dev" and the API health status.

Mobile: leave `mobile/` empty.

## Out of scope
Models, auth, real pages, deployment, Dockerfiles for the app.

## Acceptance checks
- `make db && make api` -> `curl localhost:8000/api/v1/health` returns ok with `db: true`.
- `make test` and `make lint` pass.
- `make web` -> page at localhost:5173 shows the health status from the API.
- README has a "Run locally" section with these commands.
