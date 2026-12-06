# Feature 06 — Deploy

## Goal
ireally.dev is live over HTTPS on one DigitalOcean Droplet, and a single command ships a new version.

## Scope
Images
- `backend/Dockerfile`: Python 3.12 slim, dependencies installed with uv from the lockfile (no dev group), runs as a non-root user, starts uvicorn on port 8000 without `--reload`.
- `web/Dockerfile`: multi-stage — Node builds the static site (`VITE_API_URL=/api/v1`, same origin), then a Caddy image serves `dist/` and holds the `Caddyfile`.
- `.dockerignore` files so `.venv`, `node_modules`, `.env` and git history stay out of the images.

Production stack (`deploy/`)
- `deploy/docker-compose.prod.yml`: `caddy` (ports 80 and 443, volumes for certificates), `api`, `db` (Postgres 16, named volume, **no published port**). All `restart: unless-stopped`. `api` waits for a healthy `db`.
- `deploy/Caddyfile`: `ireally.dev` with automatic HTTPS; `www.ireally.dev` redirects to it; `/api/*` is proxied to `api:8000`; everything else serves the static site with a fallback to `index.html` so React Router paths like `/watch/3` work on reload; gzip/zstd on; long cache headers for hashed `/assets/*`.
- The site address comes from a `SITE_ADDRESS` variable, so the same stack runs locally as `localhost`.
- `deploy/.env.prod.example`: `POSTGRES_PASSWORD`, `DATABASE_URL`, `WEB_ORIGIN=https://ireally.dev`, `VIEW_HASH_SALT`, `TRUSTED_PROXY=true`, `SITE_ADDRESS`. The real `.env.prod` lives only on the Droplet and is never committed.
- Migrations run (`alembic upgrade head`) every time the stack is deployed, before the API serves traffic.

Scripts and docs
- `deploy/deploy.sh <ssh-host>`: over SSH, pull the latest `main`, build the images, run migrations, restart the stack, then check `https://ireally.dev/api/v1/health` and fail loudly if it is not ok.
- `deploy/backup.sh`: `pg_dump` from the `db` container to a dated, compressed file; documented with a cron example.
- `docs/deploy.md`, written as a checklist the owner follows once:
  - Create the Droplet (Ubuntu LTS, smallest size that fits), add an SSH key, create a non-root user, enable the firewall for ports 22, 80 and 443 only, install Docker.
  - Namecheap: `A` records for `@` and `www` pointing at the Droplet IP; how to confirm they have propagated before starting Caddy (certificates fail otherwise).
  - Clone the repo, create `.env.prod`, first deploy, and add the first channel and videos with the CLI inside the `api` container.
  - How to deploy an update, read logs, take and restore a backup, and roll back to the previous commit.
- `Makefile`: `prod-local` target that runs the production stack on this machine with `SITE_ADDRESS=localhost`.
- README links to `docs/deploy.md`.

## Out of scope
CI/CD pipelines, a container registry, zero-downtime deploys, monitoring and alerting, automated off-site backups, CDN, staging environment, more than one server.

## Acceptance checks
- `make prod-local` builds and starts the full stack; `https://localhost/api/v1/health` returns ok (Caddy's local certificate), the home page loads, and reloading `/watch/1` does not 404.
- In that stack Postgres is not reachable from the host, the API container runs as a non-root user, and a view recorded through Caddy is attributed to the client address, not Caddy's.
- Restarting the stack keeps the data; `deploy/backup.sh` produces a dump that restores into an empty database.
- `make test` and `make lint` still pass.
- Owner, following `docs/deploy.md`: `https://ireally.dev` shows the feed with a valid certificate, `http://` and `www.` redirect to it, and `deploy/deploy.sh` ships a change.
