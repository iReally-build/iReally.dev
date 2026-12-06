# iReally.dev — instructions for Claude Code

## Workflow
1. Read `docs/plan.md` (architecture, data model, roadmap) and `current-feature.md`.
2. Implement only what `current-feature.md` describes. No extras.
3. Run the feature's acceptance checks; fix until they pass.
4. When done: move `current-feature.md` to `docs/features/done/NN-name.md`, tick the feature in
   `docs/plan.md`, and write the next roadmap feature into a fresh `current-feature.md`
   (same format: Goal, Scope, Out of scope, Acceptance checks).
5. Commit with a short message per feature. Stop and report; do not start the next feature unasked.

## Conventions
- Backend: Python 3.12, uv, FastAPI, SQLAlchemy 2.0 (async, asyncpg), Alembic, Pydantic v2, pytest, ruff.
  Layout: `backend/app/{main.py,config.py,db.py,models/,schemas/,routers/,services/}`.
  Routers stay thin; logic lives in `services/`. All routes under `/api/v1`.
- Web: Vite + React + TypeScript, React Router, TanStack Query, Tailwind. API calls only through `web/src/api/`.
- Mobile: Expo + TypeScript (not started until the roadmap says so).
- Config from environment variables only; keep `.env.example` current. Never commit secrets.
- Every schema change is an Alembic migration.
- Prefer simple, readable code over clever code. Small files, clear names, few dependencies.
  The owner reads this code to learn; add a brief comment where the *why* is not obvious.
