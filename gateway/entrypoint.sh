#!/bin/bash
set -e

echo "Running database migrations..."

# Check if alembic_version table exists and has a version
# If not, stamp the database with the previous migration (before Step 17)
if ! alembic current 2>/dev/null | grep -q "2025_11_10_000001"; then
    echo "Stamping database with previous migration state..."
    alembic stamp 2025_11_10_000001 || true
fi

# Now run migrations (only Step 17 should be pending)
alembic upgrade head

echo "Starting API server..."
exec gunicorn -k uvicorn.workers.UvicornWorker gateway.main:app --bind 0.0.0.0:8000 --workers 2
