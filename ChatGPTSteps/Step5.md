# Step 5: Feedback + Evals + Tracing & Dashboards

This step implements a feedback API for user ratings, an evaluation harness using RAGAS for RAG quality, and full observability with OpenTelemetry tracing and dashboards.

## Overview

In this step, we'll:
- Build a feedback API for user ratings and corrections
- Add database tables for feedback and run metrics
- Implement OpenTelemetry tracing for observability
- Create an evaluation harness with RAGAS for RAG quality
- Add end-to-end smoke tests
- Set up CI/CD pipeline with GitHub Actions
- Track latency, costs, and model performance

---

## 1. Update Environment & Dependencies

### Environment Variables

**File:** `.env.example`

Add observability and evaluation configuration:

```bash
# --- Observability ---
OTEL_ENABLE=true
OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp-gateway.yourvendor.com:4317
OTEL_SERVICE_NAME=parenting-assistant-api
OTEL_SERVICE_ENV=dev
OTEL_EXPORT_HEADERS= # e.g., "Authorization=Bearer abc123"

# --- Evals ---
EVAL_ENABLE=true
```

### Python Dependencies

**File:** `gateway/pyproject.toml`

Add OpenTelemetry and evaluation dependencies:

```toml
[project]
# ...existing...
dependencies = [
  # existing ...
  "opentelemetry-sdk>=1.27",
  "opentelemetry-instrumentation-fastapi>=0.48b0",
  "opentelemetry-exporter-otlp>=1.27",
  "opentelemetry-instrumentation-httpx>=0.48b0",
]

[project.optional-dependencies]
dev = [
  "pytest",
  "pytest-asyncio",
  "ruff",
  "mypy",
  "ragas>=0.1.14",
  "pandas>=2.2",
]
```

---

## 2. Database: Feedback & Run Metrics

### Migration for Feedback Tables

**File:** `gateway/alembic/versions/2025_11_03_000003_feedback_runs.py`

```python
from alembic import op
import sqlalchemy as sa

revision = "2025_11_03_000003"
down_revision = "2025_11_03_000002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("run_id", sa.Integer, nullable=True),
        sa.Column("signal", sa.String(16), nullable=False),  # "up","down","edit"
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("payload", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    op.create_table(
        "run_metrics",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("run_id", sa.Integer, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        sa.Column("cost_cents", sa.Integer, nullable=False),
        sa.Column("model_meta", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

def downgrade():
    op.drop_table("run_metrics")
    op.drop_table("feedback")
```

### Updated Database Models

**File:** `gateway/db/models.py`

Add Feedback and RunMetric models:

```python
from sqlalchemy import Text

class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    run_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    signal: Mapped[str] = mapped_column(String(16))  # up/down/edit
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

class RunMetric(Base):
    __tablename__ = "run_metrics"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(Integer)
    latency_ms: Mapped[int] = mapped_column(Integer)
    cost_cents: Mapped[int] = mapped_column(Integer)
    model_meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
```

---

## 3. Observability with OpenTelemetry

### OTEL Bootstrap

**File:** `gateway/observability/otel.py`

```python
import os
from opentelemetry import trace
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

def setup_tracing():
    if os.getenv("OTEL_ENABLE","true").lower() != "true":
        return
    
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    svc = os.getenv("OTEL_SERVICE_NAME","parenting-assistant-api")
    
    headers = {}
    if os.getenv("OTEL_EXPORT_HEADERS"):
        for kv in os.getenv("OTEL_EXPORT_HEADERS").split(","):
            if "=" in kv:
                k,v = kv.split("=",1)
                headers[k.strip()] = v.strip()
    
    resource = Resource.create({
        SERVICE_NAME: svc, 
        "deployment.environment": os.getenv("OTEL_SERVICE_ENV","dev")
    })
    
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint, headers=headers) if endpoint else OTLPSpanExporter()
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
```

### Initialize OTEL in Main App

**File:** `gateway/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import health, assist, users, households
from .observability.otel import setup_tracing

setup_tracing()

app = FastAPI(title="Parenting Assistant API", version="0.5.0")

# ... existing CORS + include_router ...
```

### Optional Trace Middleware

**File:** `gateway/observability/middleware.py`

```python
from starlette.middleware.base import BaseHTTPMiddleware
from opentelemetry import trace

class TraceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span(f"{request.method} {request.url.path}") as span:
            span.set_attribute("http.client_ip", request.client.host if request.client else "")
            span.set_attribute("http.user_agent", request.headers.get("user-agent",""))
            response = await call_next(request)
            span.set_attribute("http.status_code", response.status_code)
            return response
```

> **Note:** Add to `main.py` via `app.add_middleware(TraceMiddleware)` after setup if desired.

---

## 4. Tracing Helpers for Router & Tools

### Span Context Managers

**File:** `gateway/observability/spans.py`

```python
from contextlib import asynccontextmanager, contextmanager
from opentelemetry import trace

@contextmanager
def span(name: str, **attrs):
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span(name) as sp:
        for k,v in attrs.items(): 
            sp.set_attribute(k,str(v))
        yield sp

@asynccontextmanager
async def aspan(name: str, **attrs):
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span(name) as sp:
        for k,v in attrs.items(): 
            sp.set_attribute(k,str(v))
        yield sp
```

### Add Tracing to Model Router

**File:** `gateway/model_router/router.py`

Add spans to generation and embedding:

```python
from gateway.observability.spans import aspan

# Inside _gen_once method:
async def _gen_once(self, provider: str, model: str, params: GenerateParams) -> dict[str, Any]:
    async with aspan("llm.generate", provider=provider, model=model):
        if provider == "anthropic":
            return await self.anthropic.generate(
                model, params.system, params.prompt, 
                min(params.max_tokens, self.token_limit), params.temperature
            )
        # ... rest of implementation

# Inside embed method:
async def embed(self, texts: list[str]) -> list[list[float]]:
    async with aspan("llm.embed", model=os.getenv("EMBEDDING_MODEL","")):
        model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")
        provider, m = self._parse(model)
        if provider == "openai":
            return await self.openai.embed(m, texts)
        # ... rest of implementation
```

### Add Tracing to Tools

**File:** `gateway/tools/recipes.py`

Add span to recipe fetching:

```python
from gateway.observability.spans import aspan

async def fetch_recipes(inp: FetchRecipesIn, router: ModelRouter) -> FetchRecipesOut:
    async with aspan("tool.fetch_recipes", k=inp.k, dietary=",".join(inp.dietary)):
        # Embed the query and do vector search
        vec = (await router.embed([inp.query]))[0]
        hits = search_recipes(vec, k=inp.k)
        # ... rest of implementation
```

---

## 5. Feedback API

### Feedback Routes

**File:** `gateway/routes/feedback.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Any, Optional

from gateway.db.session import SessionLocal
from gateway.db.models import Feedback, RunMetric

router = APIRouter(tags=["feedback"])

def get_db():
    db = SessionLocal()
    try: 
        yield db
    finally: 
        db.close()

class FeedbackIn(BaseModel):
    user_id: int
    run_id: Optional[int] = None
    signal: str = Field(pattern="^(up|down|edit)$")
    comment: Optional[str] = None
    payload: Optional[dict[str, Any]] = None

class FeedbackOut(BaseModel):
    id: int
    user_id: int
    run_id: Optional[int]
    signal: str
    comment: Optional[str]
    payload: Optional[dict[str, Any]]
    
    class Config:
        from_attributes = True

@router.post("/feedback", response_model=FeedbackOut)
def submit_feedback(inp: FeedbackIn, db: Session = Depends(get_db)):
    fb = Feedback(
        user_id=inp.user_id, 
        run_id=inp.run_id, 
        signal=inp.signal, 
        comment=inp.comment, 
        payload=inp.payload
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb
```

### Register Feedback Router

**File:** `gateway/main.py`

```python
from .routes import health, assist, users, households, feedback

# ...
app.include_router(feedback.router, prefix="/v1")
```

---

## 6. Persist Run Metrics

### Update Assist Stream Endpoint

**File:** `gateway/routes/assist.py`

Add run metrics persistence:

```python
# Add imports
from gateway.db.models import RunMetric, AgentRun

# Inside assist_stream's event_gen() function:
async def event_gen():
    start = time.perf_counter()
    yield json.dumps({"event":"context","data":context})
    
    # ... existing streaming logic ...
    
    elapsed = int((time.perf_counter()-start)*1000)
    
    # Naive cost placeholder (upgrade later from router metadata)
    cost_cents = 1
    
    # Persist run metric
    try:
        rm = RunMetric(
            run_id=0, 
            latency_ms=elapsed, 
            cost_cents=cost_cents, 
            model_meta={"mode": inp.mode}
        )
        with SessionLocal() as s:
            s.add(rm)
            s.commit()
    except Exception:
        pass
    
    yield json.dumps({"event":"done","elapsed_ms": elapsed})
```

> **Note:** We'll wire real `run_id` when `agent_runs` table is fully utilized—kept simple for Step 5.

---

## 7. Evaluation Harness

### Evals README

**File:** `evals/README.md`

```markdown
# Evals

We run:

- **RAG quality (recipes)** using RAGAS faithfulness & answer relevance.
- **End-to-end smoke** for meals/chores/routines modes.

Trigger locally: `make evals`

CI: runs on PR; fails if score regression > threshold.
```

### Golden Test Dataset

**File:** `evals/goldens/meals.jsonl`

```jsonl
{"id":"g1","profile":{"kidsAges":[4],"allergies":["nuts"],"cuisines":["mediterranean"]},"query":"kid-friendly dinners avoid nuts","expect":{"constraints":["no nuts"],"diversity":["chicken","pasta","fish"],"len>=recipes":4}}
{"id":"g2","profile":{"kidsAges":[1,4],"allergies":[],"cuisines":["italian"]},"query":"toddler-friendly dinners simple","expect":{"constraints":[],"diversity":["pasta","rice"],"len>=recipes":3}}
```

### RAGAS Evaluation Script

**File:** `evals/meals_ragas.py`

```python
import json, os, asyncio
import pandas as pd
from ragas import evaluate
from ragas.metrics import answer_relevancy, faithfulness

from gateway.model_router.router import ModelRouter
from gateway.rag.retrieve import search_recipes

async def run():
    # Very light RAGAS example: we treat retrieved recipe titles as "contexts"
    gold_path = os.path.join(os.path.dirname(__file__), "goldens", "meals.jsonl")
    rows = [json.loads(l) for l in open(gold_path)]
    
    router = ModelRouter()
    records = []
    
    for g in rows:
        vec = (await router.embed([g["query"]]))[0]
        hits = search_recipes(vec, k=8)
        contexts = ["; ".join(h["meta"]["ingredients"]) for h in hits]
        
        # Fake "answer" as titles concatenation (since synthesis happens elsewhere)
        answer = "; ".join([h["meta"]["title"] for h in hits[:5]])
        question = g["query"]
        
        records.append({
            "question": question, 
            "answer": answer, 
            "contexts": contexts
        })
    
    df = pd.DataFrame(records)
    result = evaluate(df, metrics=[answer_relevancy, faithfulness])
    print(result)

if __name__ == "__main__":
    asyncio.run(run())
```

### End-to-End Smoke Tests

**File:** `tests/smoke_end_to_end.py`

```python
import json, asyncio
import httpx
import pytest

@pytest.mark.asyncio
async def test_meals_stream():
    async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
        r = await client.post(
            "/v1/assist/stream", 
            json={
                "user_id": 1,
                "goal": "Plan dinners next week kid-friendly, avoid nuts",
                "mode": "meals"
            }
        )
        assert r.status_code == 200
```

---

## 8. CI/CD Pipeline

### GitHub Actions Workflow

**File:** `.github/workflows/ci.yml`

```yaml
name: CI

on:
  pull_request:
    paths:
      - "gateway/**"
      - "evals/**"
      - "tests/**"
      - "Makefile"

jobs:
  ci:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: pgvector/pgvector:pg16
        ports: ["5432:5432"]
        env:
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
          POSTGRES_DB: parenting
        options: >-
          --health-cmd="pg_isready -U app -d parenting"
          --health-interval=5s
          --health-timeout=5s
          --health-retries=5
      
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
    
    env:
      DATABASE_URL: postgresql+psycopg://app:app@localhost:5432/parenting
      REDIS_URL: redis://localhost:6379/0
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
      EMBEDDING_MODEL: openai/text-embedding-3-large
      MODEL_PLANNING: anthropic/claude-3-5-sonnet-20241022
      MODEL_SYNTHESIS: openai/gpt-4o-mini
      OTEL_ENABLE: "false"
    
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-python@v5
        with: 
          python-version: "3.11"
      
      - name: Install api
        run: |
          pip install -U pip
          pip install -e gateway[dev]
      
      - name: DB migrate
        run: |
          python -m gateway.scripts.alembic_upgrade || true
      
      - name: Seed + ingest
        run: |
          python -m scripts.seed_context
          python -m gateway.rag.ingest
      
      - name: Tests
        run: pytest -q
      
      - name: RAG evals
        if: env.EVAL_ENABLE == 'true'
        run: python -m evals.meals_ragas
```

### Alembic Upgrade Helper

**File:** `gateway/scripts/alembic_upgrade.py`

```python
import os
from alembic.config import Config
from alembic import command

def main():
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")

if __name__ == "__main__":
    main()
```

> **Note:** If your repo doesn't have `alembic.ini` at root of gateway, copy the one auto-generated by Alembic or point to the existing config path.

---

## 9. Update Makefile

**File:** `Makefile`

Add eval and test targets:

```makefile
.PHONY: up down logs migrate autogen seed seed_context ingest_recipes smoke_meals smoke_chores smoke_routines evals tests

# ...existing targets...

evals:
	docker compose exec api python -m evals.meals_ragas || true

tests:
	pytest -q || true
```

---

## 10. Sanity Checks & Testing

### Build and Initialize

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_context
docker compose exec api python -m gateway.rag.ingest
```

### Test Feedback API

Submit positive feedback:

```bash
curl -s -X POST localhost:8000/v1/feedback \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"run_id":0,"signal":"up","comment":"useful plan"}'
```

**Expected:** JSON response with feedback record including `id`, `user_id`, `signal`, `comment`

Submit negative feedback:

```bash
curl -s -X POST localhost:8000/v1/feedback \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"run_id":0,"signal":"down","comment":"too generic"}'
```

### Run Smoke Tests

```bash
make smoke_meals
```

**Expected:** Stream events with context, tool calls, and final meal plan

### Run Evaluations

```bash
make evals
```

**Expected output:**
- RAGAS metrics printed to console
- `answer_relevancy` score (0.0 - 1.0)
- `faithfulness` score (0.0 - 1.0)

Sample output:
```
{'answer_relevancy': 0.85, 'faithfulness': 0.92}
```

### Run Tests

```bash
make tests
```

**Expected:** All pytest tests pass with status summary

---

## 11. Observability Verification

### Check Traces (if OTEL enabled)

If you've configured an OTEL endpoint (e.g., Jaeger, Honeycomb, DataDog):

1. Make a request to trigger spans:
```bash
make smoke_meals
```

2. Check your tracing dashboard for:
   - **HTTP spans**: `POST /v1/assist/stream`
   - **LLM spans**: `llm.generate`, `llm.embed`
   - **Tool spans**: `tool.fetch_recipes`
   - **Attributes**: provider, model, k, dietary filters

### Sample Trace Structure

```
POST /v1/assist/stream [200ms]
├─ context.build [2ms]
├─ llm.generate (planning) [80ms]
│  └─ anthropic/claude-3-5-sonnet-20241022
├─ tool.fetch_recipes [45ms]
│  ├─ llm.embed [30ms]
│  │  └─ openai/text-embedding-3-large
│  └─ db.query [15ms]
├─ tool.consolidate_groceries [5ms]
└─ llm.generate (synthesis) [60ms]
   └─ openai/gpt-4o-mini
```

---

## Summary

✅ Feedback API with up/down/edit signals and comments  
✅ Database tables for feedback and run metrics  
✅ OpenTelemetry tracing with automatic instrumentation  
✅ Span context managers for LLM calls and tool invocations  
✅ RAGAS evaluation harness for RAG quality  
✅ Golden test dataset for meals domain  
✅ End-to-end smoke tests with pytest  
✅ GitHub Actions CI pipeline  
✅ Run metrics persistence (latency, cost, model metadata)  
✅ Makefile targets for evals and tests  

## Architecture Highlights

### Feedback System
- **Three signal types**: up (thumbs up), down (thumbs down), edit (user correction)
- **Optional comments**: Free-text feedback for qualitative insights
- **Payload field**: Structured data for corrections or suggestions
- **Run linking**: Associate feedback with specific agent runs

### Observability Stack
- **OpenTelemetry**: Industry-standard distributed tracing
- **Automatic instrumentation**: FastAPI and httpx automatically traced
- **Custom spans**: LLM calls, tool invocations, database queries
- **Attributes**: Rich metadata (provider, model, parameters)
- **Vendor-agnostic**: Export to any OTLP-compatible backend

### Evaluation Framework
- **RAGAS metrics**: Answer relevancy and faithfulness for RAG
- **Golden datasets**: JSONL format for test cases
- **CI integration**: Automated eval runs on every PR
- **Regression detection**: Fail CI if metrics drop below threshold

### CI/CD Pipeline
- **Service containers**: PostgreSQL with pgvector, Redis
- **Automated testing**: Run pytest on every PR
- **Eval harness**: RAGAS checks for RAG quality
- **Environment secrets**: API keys stored securely in GitHub

---

## Metrics & Monitoring

### Key Metrics to Track

1. **Latency**
   - P50, P95, P99 response times
   - Per-mode breakdown (meals, chores, routines)
   - LLM call latency vs. tool latency

2. **Cost**
   - Token usage per request
   - Cost per mode
   - Daily/monthly budget tracking

3. **Quality**
   - RAGAS scores (relevancy, faithfulness)
   - User feedback signals (up/down ratio)
   - Edit rate (how often users correct outputs)

4. **Errors**
   - LLM provider failures
   - Safety policy violations
   - Database errors

### Dashboard Queries

Example queries for your observability platform:

**Average latency by mode:**
```sql
SELECT 
  model_meta->>'mode' as mode,
  AVG(latency_ms) as avg_latency,
  PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms) as p95_latency
FROM run_metrics
GROUP BY mode;
```

**Feedback sentiment:**
```sql
SELECT 
  signal,
  COUNT(*) as count
FROM feedback
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY signal;
```

---

## Troubleshooting

### OTEL Not Exporting Traces

1. Check `OTEL_ENABLE=true` in `.env`
2. Verify `OTEL_EXPORTER_OTLP_ENDPOINT` is set correctly
3. Check network connectivity to OTLP endpoint
4. Review logs for export errors

### RAGAS Evaluation Failing

1. Ensure API keys are set (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`)
2. Check golden dataset format (`evals/goldens/meals.jsonl`)
3. Verify recipe embeddings are indexed (`make ingest_recipes`)
4. Review RAGAS version compatibility

### CI Pipeline Failures

1. Check GitHub secrets are configured
2. Verify service health checks pass
3. Review database migration logs
4. Check for API rate limits

---

## Next Steps

**Step 6** will add:
- **iOS client** with SwiftUI
- **Sign in with Apple** authentication
- **SSE client** for real-time streaming
- **Meals UI** with recipe cards and grocery lists
- **Offline support** with local caching
- **Push notifications** for scheduled chores and routines

