FROM python:3.14.11-slim-bookworm@sha256:e08165d28f0b838b25aba0a791cbea74e5d7e1136c20b45652d70ce0e0663e2a

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /uvx /bin/
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_CACHE_DIR=/tmp/uv-cache \
    UV_NO_SYNC=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
COPY data/synthetic-v1/manifest.json ./data/synthetic-v1/manifest.json
COPY ranking ./ranking
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /tmp/uv-cache /app/private \
    && chown -R appuser:appuser /app /tmp/uv-cache
USER 10001:10001

EXPOSE 8000
CMD ["uv", "run", "--frozen", "uvicorn", "careerlens.composition:build_app", "--factory", "--no-access-log", "--host", "0.0.0.0", "--port", "8000"]
