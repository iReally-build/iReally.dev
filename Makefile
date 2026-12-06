# Load .env (if present) and export its variables to every command below.
-include .env
export

.PHONY: db migrate api web mobile test lint prod-local prod-local-down

db: ## start Postgres and wait until it accepts connections
	docker compose up -d --wait db

migrate: ## apply all database migrations (needs `make db`)
	cd backend && uv run alembic upgrade head

# By default the API only answers this computer. A phone on the same Wi-Fi
# needs `make api API_HOST=0.0.0.0`, which lets other devices on the network
# reach it too.
API_HOST ?= 127.0.0.1

api: ## run the API with auto-reload on :8000
	cd backend && uv run uvicorn app.main:app --reload --host $(API_HOST) --port 8000

web: ## run the web dev server on :5173
	cd web && npm install && npm run dev

mobile: ## run the Expo dev server for the phone app
	cd mobile && npm install && npx expo start

test: ## backend tests (needs `make db`)
	cd backend && uv run pytest

lint:
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd web && npm run lint
	cd mobile && npm run typecheck

# The production stack (Caddy + API + Postgres) on this machine, at
# https://localhost. GitHub sign-in does not work here (placeholder OAuth app). Every variable is set here because `export` above would
# otherwise leak the development .env into the production containers.
PROD_LOCAL = SITE_ADDRESS=localhost WEB_ORIGIN=https://localhost TRUSTED_PROXY=true \
	POSTGRES_PASSWORD=local-only VIEW_HASH_SALT=local-only \
	GITHUB_CLIENT_ID=local-only GITHUB_CLIENT_SECRET=local-only \
	JWT_SECRET=local-only-secret-of-at-least-32-characters \
	DATABASE_URL=postgresql+asyncpg://ireally:local-only@db:5432/ireally \
	docker compose -f deploy/docker-compose.prod.yml

prod-local: ## build and start the production stack locally (needs ports 80 and 443)
	$(PROD_LOCAL) up -d --build --wait

prod-local-down: ## stop it (add `-v` by hand to also delete its data)
	$(PROD_LOCAL) down
