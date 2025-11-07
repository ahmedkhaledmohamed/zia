FROM python:3.11-slim
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
# Build context is repository root (/), so use gateway/ prefix
COPY gateway/pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .

# Copy application code
COPY gateway/gateway ./gateway
COPY gateway/alembic.ini ./
COPY gateway/alembic ./alembic

# Set environment
ENV PYTHONUNBUFFERED=1

# Run the online evaluation worker
CMD ["python", "-m", "gateway.eval.online_worker"]
