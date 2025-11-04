# This is a root-level Dockerfile for DigitalOcean App Platform auto-detection
# The actual Dockerfile is in docker/Dockerfile

# Include the docker directory content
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
COPY docker/start.sh ./docker/start.sh
RUN chmod +x ./docker/start.sh
ENV PYTHONUNBUFFERED=1

# Step 9: Production entrypoint with migrations + Gunicorn
CMD ["bash", "docker/start.sh"]
