FROM python:3.14.11-slim-bookworm@sha256:e08165d28f0b838b25aba0a791cbea74e5d7e1136c20b45652d70ce0e0663e2a AS base

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_CACHE_DIR=/tmp/uv-cache \
    UV_NO_SYNC=1 \
    PATH=/app/.venv/bin:$PATH

FROM base AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

FROM base AS runtime
COPY --from=build /app /app
COPY migrations ./migrations
COPY alembic.ini ./
COPY data/synthetic-v1/manifest.json ./data/synthetic-v1/manifest.json
COPY ranking ./ranking

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /tmp/uv-cache /app/private \
    && chown appuser:appuser /app/private /tmp/uv-cache
USER 10001:10001

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3)"]
CMD ["uvicorn", "careerlens.composition:build_app", "--factory", "--no-access-log", "--host", "0.0.0.0", "--port", "8000"]

FROM runtime AS production
USER root
RUN rm -rf /usr/local/lib/python3.14/site-packages/pip* /usr/local/bin/pip* /usr/local/lib/python3.14/ensurepip
ADD --checksum=sha256:90a6f1a7978a1b1b096dca6c57511ca48d3b8cf052f8e704baf358f34ea2f21b --chmod=0444 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem /app/rds.pem
USER 10001:10001
ENV APP_ENV=production CHAT_PROVIDER=disabled
COPY artifacts/minilm/model.onnx artifacts/minilm/tokenizer.json ./artifacts/minilm/
RUN python -c "from careerlens.adapters.outbound.minilm import ROOT, verify; verify(ROOT)"

FROM runtime AS local
COPY --from=build /bin/uv /bin/uv
CMD ["uv", "run", "--frozen", "uvicorn", "careerlens.composition:build_app", "--factory", "--no-access-log", "--host", "0.0.0.0", "--port", "8000"]
