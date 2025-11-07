FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .
COPY gateway ./gateway
COPY alembic.ini ./
COPY alembic ./alembic
COPY scripts ./scripts
# Note: secrets/ not needed in production (JWT keys provided via env vars)
ENV PYTHONUNBUFFERED=1

# Step 8: Production entrypoint with Gunicorn
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "gateway.main:app", "--bind", "0.0.0.0:8000", "--workers", "2"]
