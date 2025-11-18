#!/bin/bash
set -e

echo "Running database migrations..."

# Run migrations (idempotent - will apply any pending migrations)
alembic upgrade head

echo "Starting API server..."
exec gunicorn -k uvicorn.workers.UvicornWorker gateway.main:app --bind 0.0.0.0:8000 --workers 2
