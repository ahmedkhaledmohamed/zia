# Step 1 — Repos + Platform Skeleton (Docker, FastAPI, DB) ✅

Below is a copy-paste kit. Use Cursor/Claude/Copilot to create files quickly.

## 1. Create repos

- **Repo 1:** `parenting-assistant-platform` (server mono-repo)
- **Repo 2:** `parenting-assistant-ios` (we'll touch in Step 20)

## 2. In `parenting-assistant-platform/`, add files

### docker-compose.yml

```yaml
version: "3.9"
services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
      POSTGRES_DB: parenting
    ports: ["5432:5432"]
    volumes: [db_data:/var/lib/postgresql/data]
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
  api:
    build: ./gateway
    env_file: .env
    depends_on: [db, redis]
    ports: ["8000:8000"]
    command: uvicorn gateway.main:app --host 0.0.0.0 --port 8000 --reload
volumes:
  db_data:
```

### .env.example

```env
DATABASE_URL=postgresql+psycopg://app:app@db:5432/parenting
REDIS_URL=redis://redis:6379/0
JWT_SECRET=change-me
JWT_ISSUER=parenting-assistant
APPLE_TEAM_ID=your_team
APPLE_KEY_ID=your_key_id
APPLE_PRIVATE_KEY_BASE64=base64-encoded-p8
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
TOGETHER_API_KEY=
```

### Makefile

```makefile
.PHONY: up down logs migrate alembic autogen seed
up: ; docker compose up -d
down: ; docker compose down
logs: ; docker compose logs -f api
migrate: ; docker compose exec api alembic upgrade head
autogen: ; docker compose exec api alembic revision --autogenerate -m "auto"
seed: ; docker compose exec api python -m scripts.seed
```

## 3. Gateway package

### Directory Structure

```
gateway/
  Dockerfile
  pyproject.toml
  gateway/
    __init__.py
    main.py
    deps.py
    config.py
    auth.py
    sse.py
    routes/
      health.py
      assist.py
    db/
      __init__.py
      base.py
      models.py
      session.py
  alembic/
    env.py
    script.py.mako
    versions/  (empty for now)
  scripts/
    seed.py
```

### gateway/Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install -U pip-tools && pip install -e .
COPY gateway ./gateway
COPY alembic ./alembic
COPY scripts ./scripts
ENV PYTHONUNBUFFERED=1
```

### gateway/pyproject.toml

```toml
[project]
name = "parenting-assistant-gateway"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.30",
  "pydantic>=2.9",
  "python-jose[cryptography]>=3.3.0",
  "httpx>=0.27",
  "redis>=5.0",
  "psycopg[binary,pool]>=3.2",
  "sqlalchemy>=2.0",
  "alembic>=1.13",
  "opentelemetry-sdk>=1.27",
  "opentelemetry-instrumentation-fastapi>=0.48b0",
  "opentelemetry-exporter-otlp>=1.27",
  "pgvector>=0.3.2",
  "orjson>=3.10",
]

[project.optional-dependencies]
dev = ["pytest", "pytest-asyncio", "ruff", "mypy"]

[tool.ruff]
line-length = 100
```

### gateway/config.py

```python
from pydantic import BaseModel
import os

class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://app:app@db/parenting")
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev")
    jwt_issuer: str = os.getenv("JWT_ISSUER", "parenting-assistant")

settings = Settings()
```

### gateway/db/base.py

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

### gateway/db/models.py

```python
from sqlalchemy import String, Integer, DateTime, JSON, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    apple_sub: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

class Household(Base):
    __tablename__ = "households"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    prefs: Mapped[dict] = mapped_column(JSON)  # {adults,kidsAges,allergies,cuisines}
    user = relationship("User")

class AgentRun(Base):
    __tablename__ = "agent_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    graph: Mapped[str] = mapped_column(String(64))
    state: Mapped[dict] = mapped_column(JSON)
    cost_cents: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
```

### gateway/db/session.py

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from gateway.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
```

### gateway/alembic/env.py

```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os, sys

sys.path.append(os.getcwd())
from gateway.db.base import Base  # noqa
from gateway.db import models  # noqa

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
DB_URL = os.getenv("DATABASE_URL")

def run_migrations_offline():
    context.configure(url=DB_URL, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    connectable = engine_from_config(
        {"sqlalchemy.url": DB_URL}, prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### gateway/main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import health, assist

app = FastAPI(title="Parenting Assistant API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True
)

app.include_router(health.router, prefix="/v1")
app.include_router(assist.router, prefix="/v1")
```

### gateway/routes/health.py

```python
from fastapi import APIRouter
router = APIRouter()

@router.get("/health")
def health():
    return {"status": "ok"}
```

### gateway/sse.py

```python
from fastapi import Response
from typing import AsyncIterator

def sse_response(gen: AsyncIterator[str]) -> Response:
    async def body():
        async for chunk in gen:
            yield f"data: {chunk}\n\n"
    return Response(content=body(), media_type="text/event-stream")
```

### gateway/routes/assist.py (stubbed streaming)

```python
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio, json, time

router = APIRouter()

@router.post("/assist/stream")
async def assist_stream():
    async def event_gen():
        # demo stream: token chunks + done
        for token in ["Planning weekly meals...", " Fetching recipes...", " Consolidating list..."]:
            await asyncio.sleep(0.5)
            yield json.dumps({"event":"token","data":token})
        yield json.dumps({"event":"done","elapsed_ms": int(1000*time.perf_counter())})
    return StreamingResponse(event_gen(), media_type="text/event-stream")
```

### gateway/routes/__init__.py

```python
# empty
```

### alembic/script.py.mako

(use Alembic default; Cursor can scaffold)

### scripts/seed.py

```python
from gateway.db.session import SessionLocal, engine
from gateway.db.base import Base

def run():
    Base.metadata.create_all(bind=engine)
    print("DB initialized.")

if __name__ == "__main__":
    run()
```

## 4. Bring it up

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec api alembic revision --autogenerate -m "init"
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed
curl -s localhost:8000/v1/health
```

You should get: `{"status":"ok"}`

And `/v1/assist/stream` will stream simple demo events.

---

## What's next (Step 2 preview)

- Add users/households routes + context builder service
- Wire Postgres pgvector extension + vectors table
- Implement model router interface + provider stubs
- Replace /assist/stream stub with real planner→tool flow (even if tools are mocks)

If you want, say **"Proceed to Step 2"** and I'll paste the context tables/migrations, pgvector setup, and the Context Builder service with example query code.
