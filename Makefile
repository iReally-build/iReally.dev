# Load .env (if present) and export its variables to every command below.
-include .env
export

.PHONY: db migrate api web test lint

db: ## start Postgres and wait until it accepts connections
	docker compose up -d --wait db

migrate: ## apply all database migrations (needs `make db`)
	cd backend && uv run alembic upgrade head

api: ## run the API with auto-reload on :8000
	cd backend && uv run uvicorn app.main:app --reload --port 8000

web: ## run the web dev server on :5173
	cd web && npm install && npm run dev

test: ## backend tests (needs `make db`)
	cd backend && uv run pytest

lint:
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd web && npm run lint
