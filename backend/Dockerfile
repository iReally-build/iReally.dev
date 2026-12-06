# Production image for the API.
FROM python:3.12-slim

# uv comes as a single binary; copy it from its official image.
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Install dependencies before copying the code: Docker caches this layer, so
# a code-only change does not reinstall everything. --frozen uses uv.lock
# exactly; --no-dev leaves out pytest and ruff.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

# Do not run as root: if the app is ever compromised, the attacker gets an
# unprivileged user inside the container.
RUN useradd --system --no-create-home --uid 10001 app
USER app

EXPOSE 8000
# Apply migrations, then start the server. If a migration fails the server
# never starts, so the API cannot run against an outdated schema.
# `exec` makes uvicorn the main process so it receives stop signals.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
