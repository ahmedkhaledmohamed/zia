FROM python:3.11-slim

# Cache bust: Force rebuild to include expanded seed files
ARG CACHE_BUST=2025-11-20-meal-seeds

WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .
COPY gateway ./gateway
COPY data ./gateway/data
COPY alembic.ini ./
COPY alembic ./alembic
COPY scripts ./scripts
# Note: secrets/ not needed in production (JWT keys provided via env vars)
ENV PYTHONUNBUFFERED=1

# Step 25: Entrypoint script for migrations + server startup (cache bust for fixed migration logic)
COPY entrypoint.sh ./
RUN chmod +x entrypoint.sh
CMD ["./entrypoint.sh"]
