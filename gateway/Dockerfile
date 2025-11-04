FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .
COPY gateway ./gateway
COPY alembic.ini ./
COPY alembic ./alembic
COPY scripts ./scripts
ENV PYTHONUNBUFFERED=1
