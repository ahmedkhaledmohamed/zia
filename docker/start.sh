#!/usr/bin/env bash
set -euo pipefail

echo "[start] applying migrations..."
alembic upgrade head || { echo "[start] alembic failed"; exit 1; }

echo "[start] launching gunicorn..."
exec gunicorn -k uvicorn.workers.UvicornWorker gateway.main:app \
  --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --timeout 120
