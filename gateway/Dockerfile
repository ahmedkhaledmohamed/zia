FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY gateway/pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .
COPY gateway/gateway ./gateway
COPY gateway/alembic.ini ./
COPY gateway/alembic ./alembic
COPY gateway/scripts ./scripts
COPY secrets ./secrets
ENV PYTHONUNBUFFERED=1

# Step 8: Production entrypoint with Gunicorn
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "gateway.main:app", "--bind", "0.0.0.0:8000", "--workers", "2"]
