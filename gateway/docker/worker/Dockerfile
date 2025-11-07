FROM python:3.11-slim
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
# Build context should be /gateway (parent of docker/worker/)
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .

# Copy application code
COPY gateway ./gateway
COPY alembic.ini ./
COPY alembic ./alembic

# Set environment
ENV PYTHONUNBUFFERED=1

# Run the online evaluation worker
CMD ["python", "-m", "gateway.eval.online_worker"]
