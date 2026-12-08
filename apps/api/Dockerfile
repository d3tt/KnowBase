# syntax=docker/dockerfile:1
# KnowBase API — image produksi (dipakai Render).
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

# Secret `ca_bundle` opsional: hanya untuk build di belakang proxy TLS (tidak dipakai di Render).
RUN --mount=type=secret,id=ca_bundle,required=false \
    if [ -f /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi; \
    pip install --no-cache-dir uv==0.11.32

WORKDIR /app

# Dependency dulu (lapisan cache), baru kode.
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca_bundle,required=false \
    if [ -f /run/secrets/ca_bundle ]; then export SSL_CERT_FILE=/run/secrets/ca_bundle; fi; \
    uv sync --frozen --no-dev --no-install-project

COPY app ./app

# Jalankan sebagai user non-root.
RUN useradd --create-home --uid 10001 knowbase && chown -R knowbase /app
USER knowbase

ENV PATH="/app/.venv/bin:$PATH" \
    APP_ENV=production \
    PORT=8000
EXPOSE 8000

# 1 worker proses: thread worker ingestion berjalan di dalamnya.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
