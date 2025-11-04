# Step 3: Providers + RAG + Tools + Planner

This step implements real model providers (OpenAI + Anthropic), adds a minimal RAG indexer & retriever for recipes, and introduces typed tools with Pydantic IO (fetch_recipes, consolidate_groceries) plus a simple planner that makes `/assist/stream` do real work.

## Overview

In this step, we'll:
- Wire real OpenAI and Anthropic providers into ModelRouter
- Build a RAG system with pgvector for recipe search
- Create typed tools with Pydantic schemas
- Implement a simple meal planner that orchestrates tools
- Enable real streaming responses with tool calls

---

## 1. Update Environment & Dependencies

### Environment Variables

**File:** `.env.example`

```bash
# ...existing...

OPENAI_API_KEY=
ANTHROPIC_API_KEY=

MODEL_PLANNING=anthropic/claude-3-5-sonnet-20241022
MODEL_SYNTHESIS=openai/gpt-4o-mini
EMBEDDING_MODEL=openai/text-embedding-3-large
```

### Python Dependencies

**File:** `gateway/pyproject.toml`

Add OpenAI and Anthropic clients:

```toml
[project]
# ...existing...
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
  "openai>=1.51.0",
  "anthropic>=0.34.2",
]
```

---

## 2. Model Router with Real Providers

### OpenAI Provider

**File:** `gateway/model_router/providers/openai.py`

```python
from typing import Any, Optional
from pydantic import BaseModel
from openai import AsyncOpenAI

class OpenAIClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate(self, model: str, system: Optional[str], prompt: str, max_tokens: int, temperature: float) -> dict[str, Any]:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        
        resp = await self.client.chat.completions.create(
            model=model, messages=msgs, max_tokens=max_tokens, temperature=temperature
        )
        out = resp.choices[0].message.content or ""
        return {"provider":"openai", "model":model, "output_text": out}

    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=model, input=texts)
        return [d.embedding for d in resp.data]
```

### Anthropic Provider

**File:** `gateway/model_router/providers/anthropic.py`

```python
from typing import Any, Optional
from pydantic import BaseModel
from anthropic import AsyncAnthropic

class AnthropicClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncAnthropic(api_key=api_key)

    async def generate(self, model: str, system: Optional[str], prompt: str, max_tokens: int, temperature: float) -> dict[str, Any]:
        msgs = [{"role":"user","content": prompt}]
        resp = await self.client.messages.create(
            model=model,
            system=system or "",
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        out = "".join([c.text for c in resp.content if hasattr(c, "text")])
        return {"provider":"anthropic", "model":model, "output_text": out}
```

### Updated Model Router

**File:** `gateway/model_router/router.py`

```python
from typing import Optional, Literal, Any
from pydantic import BaseModel
import os

from .providers.openai import OpenAIClient
from .providers.anthropic import AnthropicClient

ProviderName = Literal["openai","anthropic","together","hf"]

class GenerateParams(BaseModel):
    system: Optional[str] = None
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.2
    json_schema: Optional[dict] = None
    tools: Optional[list[dict]] = None
    model_hint: Optional[str] = None
    budget_cents: int = 5

class ModelRouter:
    def __init__(self):
        self.openai = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        self.anthropic = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model_planning = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-20241022")
        self.model_synthesis = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")

    def _parse(self, spec: str) -> tuple[str, str]:
        # "openai/gpt-4o-mini" -> ("openai","gpt-4o-mini")
        parts = spec.split("/", 1)
        if len(parts) == 1:
            return "openai", parts[0]
        return parts[0], parts[1]

    async def generate(self, params: GenerateParams, phase: Literal["planning","synthesis"]="planning") -> dict[str, Any]:
        model_spec = params.model_hint or (self.model_planning if phase=="planning" else self.model_synthesis)
        provider, model = self._parse(model_spec)
        
        if provider == "anthropic":
            return await self.anthropic.generate(model, params.system, params.prompt, params.max_tokens, params.temperature)
        elif provider == "openai":
            return await self.openai.generate(model, params.system, params.prompt, params.max_tokens, params.temperature)
        else:
            # stubs for together/hf later
            return {"provider":"stub","model":"stub-0","output_text":"(stubbed provider)"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")
        provider, m = self._parse(model)
        if provider == "openai":
            return await self.openai.embed(m, texts)
        raise NotImplementedError("Embedding only wired for OpenAI in step 3.")
```

---

## 3. RAG Indexer & Retriever

### Recipe Seed Data

**File:** `gateway/data/recipes_seed.json`

```json
[
  {
    "id": "r1",
    "title": "Baked Chicken & Rice",
    "ingredients": ["chicken breast", "rice", "broccoli", "olive oil", "salt", "pepper"],
    "tags": ["dinner","kid-friendly","no-nuts"]
  },
  {
    "id": "r2",
    "title": "Veggie Quesadilla",
    "ingredients": ["tortilla", "cheddar", "bell pepper", "onion"],
    "tags": ["lunch","vegetarian","no-nuts"]
  },
  {
    "id": "r3",
    "title": "Pasta with Hidden Veg",
    "ingredients": ["pasta", "tomato sauce", "carrot", "zucchini", "parmesan"],
    "tags": ["dinner","vegetarian"]
  },
  {
    "id": "r4",
    "title": "Salmon, Potatoes & Broccoli",
    "ingredients": ["salmon", "potatoes", "broccoli", "lemon"],
    "tags": ["dinner","omega-3"]
  },
  {
    "id": "r5",
    "title": "Turkey Sandwich",
    "ingredients": ["bread", "turkey", "lettuce", "tomato"],
    "tags": ["lunch","protein"]
  }
]
```

### Ingestion Script

**File:** `gateway/rag/ingest.py`

```python
import json, os, asyncio
from sqlalchemy import text
from gateway.db.session import engine
from gateway.model_router.router import ModelRouter

RECIPES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "recipes_seed.json")

async def run():
    router = ModelRouter()
    
    with engine.begin() as conn:
        # ensure vector extension
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    
    with open(RECIPES_PATH, "r") as f:
        docs = json.load(f)
    
    texts = [f"{d['title']}\n" + "\n".join(d.get('ingredients', [])) for d in docs]
    embs = await router.embed(texts)
    
    with engine.begin() as conn:
        for d, e in zip(docs, embs):
            conn.execute(
                text("INSERT INTO vectors (kind, doc_id, embedding, meta) VALUES (:k,:id,:emb,:m) "
                     "ON CONFLICT (kind, doc_id) DO UPDATE SET embedding=:emb, meta=:m"),
                {"k":"recipe", "id": d["id"], "emb": f"[{','.join(map(str, e))}]", "m": json.dumps(d)}
            )
    
    print(f"Ingested {len(docs)} recipes.")

if __name__ == "__main__":
    asyncio.run(run())
```

### Retrieval Functions

**File:** `gateway/rag/retrieve.py`

```python
from sqlalchemy import text
from gateway.db.session import engine
from typing import List, Dict

def search_recipes(query_vec: list[float], k: int = 8) -> list[Dict]:
    sql = """
    SELECT meta, (embedding <-> :q::vector) AS dist
    FROM vectors
    WHERE kind='recipe'
    ORDER BY embedding <-> :q::vector
    LIMIT :k
    """
    q = f"[{','.join(map(str, query_vec))}]"
    out = []
    
    with engine.begin() as conn:
        rows = conn.execute(text(sql), {"q": q, "k": k}).mappings()
        for r in rows:
            out.append({"meta": r["meta"], "distance": float(r["dist"])})
    
    return out
```

### Additional Migration

**File:** `gateway/alembic/versions/2025_11_03_000002_pgtrgm_idx.py`

```python
from alembic import op
import sqlalchemy as sa

revision = "2025_11_03_000002"
down_revision = "2025_11_03_000001"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    # optional metadata table for recipes text search later (not strictly needed in step 3)
    # we rely on vector search primarily in this step.

def downgrade():
    pass
```

---

## 4. Typed Tools (Pydantic IO)

### Recipe Fetching Tool

**File:** `gateway/tools/recipes.py`

```python
from pydantic import BaseModel
from typing import List
from gateway.model_router.router import ModelRouter
from gateway.rag.retrieve import search_recipes

class FetchRecipesIn(BaseModel):
    query: str
    dietary: List[str] = []
    k: int = 8

class Recipe(BaseModel):
    id: str
    title: str
    ingredients: List[str]
    tags: List[str] = []

class FetchRecipesOut(BaseModel):
    recipes: List[Recipe]

async def fetch_recipes(inp: FetchRecipesIn, router: ModelRouter) -> FetchRecipesOut:
    # Embed the query and do vector search
    vec = (await router.embed([inp.query]))[0]
    hits = search_recipes(vec, k=inp.k)
    
    out: List[Recipe] = []
    for h in hits:
        m = h["meta"]
        # dietary filter (simple)
        if any(d.lower() in " ".join(m.get("tags", [])).lower() for d in inp.dietary) or not inp.dietary:
            out.append(Recipe(
                id=m["id"], 
                title=m["title"], 
                ingredients=m.get("ingredients", []), 
                tags=m.get("tags", [])
            ))
    
    return FetchRecipesOut(recipes=out)
```

### Grocery Consolidation Tool

**File:** `gateway/tools/groceries.py`

```python
from pydantic import BaseModel
from typing import List, Dict
from collections import defaultdict

class GroceryItem(BaseModel):
    name: str
    qty: float | None = None
    unit: str | None = None
    aisle: str | None = None

class ConsolidateGroceriesIn(BaseModel):
    ingredients: List[str]

class ConsolidateGroceriesOut(BaseModel):
    aisles: Dict[str, List[GroceryItem]]

def _normalize(name: str) -> str:
    return name.strip().lower()

def _guess_aisle(name: str) -> str:
    nm = name.lower()
    if any(x in nm for x in ["lettuce","tomato","broccoli","pepper","banana","lemon","potato"]): 
        return "produce"
    if any(x in nm for x in ["milk","yogurt","cheddar","parmesan"]): 
        return "dairy"
    if any(x in nm for x in ["chicken","turkey","salmon"]): 
        return "meat"
    if any(x in nm for x in ["bread","tortilla"]): 
        return "bakery"
    return "pantry"

def consolidate_groceries(inp: ConsolidateGroceriesIn) -> ConsolidateGroceriesOut:
    bucket = defaultdict(list)
    seen: dict[str, GroceryItem] = {}
    
    for raw in inp.ingredients:
        base = _normalize(raw)
        aisle = _guess_aisle(base)
        if base in seen:
            continue
        item = GroceryItem(name=base, aisle=aisle)
        seen[base] = item
    
    for it in seen.values():
        bucket[it.aisle or "pantry"].append(it)
    
    return ConsolidateGroceriesOut(aisles=bucket)
```

---

## 5. Minimal Planner (Meals Mode)

**File:** `gateway/orchestrator/simple_planner.py`

```python
import asyncio, json
from typing import AsyncIterator, Dict, Any, List
from gateway.model_router.router import ModelRouter, GenerateParams
from gateway.tools.recipes import fetch_recipes, FetchRecipesIn
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn

async def plan_meals_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    # 1) Interpret goal -> query (planning model)
    plan_prompt = f"""
You are a meal planner for a family. Context: {json.dumps(context.get('profile',{}))}
User goal: {goal}
Return a short search query string only, suitable for recipe retrieval (e.g., "kid friendly dinners no nuts").
"""
    yield json.dumps({"event":"token","data":"Planning..."})
    
    q = (await router.generate(
        GenerateParams(prompt=plan_prompt, max_tokens=32, temperature=0.1), 
        phase="planning"
    ))["output_text"].strip()
    
    # 2) Retrieve recipes
    yield json.dumps({"event":"tool_call","data":{"name":"fetch_recipes","args":{"query": q, "k": 8}}})
    
    recs = await fetch_recipes(
        FetchRecipesIn(query=q, dietary=context.get("profile",{}).get("allergies", []), k=8), 
        router
    )
    yield json.dumps({"event":"tool_result","data":{"name":"fetch_recipes","count": len(recs.recipes)}})
    
    # 3) Consolidate ingredients
    ingredients: List[str] = []
    for r in recs.recipes:
        ingredients.extend(r.ingredients)
    
    yield json.dumps({"event":"tool_call","data":{"name":"consolidate_groceries","args":{"ingredients":"<list>"}}})
    
    groc = consolidate_groceries(ConsolidateGroceriesIn(ingredients=ingredients))
    yield json.dumps({"event":"tool_result","data":{"name":"consolidate_groceries","aisles": list(groc.aisles.keys())}})
    
    # 4) Synthesize brief plan text
    synth_prompt = f"Create a concise weekly meal outline using these recipe titles: {[r.title for r in recs.recipes]}. Tone: family-friendly."
    
    out = (await router.generate(
        GenerateParams(prompt=synth_prompt, max_tokens=220, temperature=0.3), 
        phase="synthesis"
    ))["output_text"]
    
    final = {"query": q, "plan_text": out, "grocery": groc.model_dump()}
    yield json.dumps({"event":"final","data": final})
```

---

## 6. Wire Planner into Assist Route

**File:** `gateway/routes/assist.py`

```python
from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream

router = APIRouter(tags=["assist"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class AssistIn(BaseModel):
    user_id: int
    goal: str
    mode: str | None = None  # "meals" | "chores" | "routines"
    budget_cents: int = 10

@router.post("/assist/stream")
async def assist_stream(inp: AssistIn = Body(...), db: Session = Depends(get_db)):
    context = build_context(db=db, user_id=inp.user_id, domains=[inp.mode] if inp.mode else [])
    router = ModelRouter()

    async def event_gen():
        start = time.perf_counter()
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.1)
        
        if inp.mode == "meals":
            async for ev in plan_meals_stream(inp.goal, context, router):
                yield ev
        else:
            # default stub
            for token in ["Planning...", " Retrieving..."]:
                await asyncio.sleep(0.3)
                yield json.dumps({"event":"token","data":token})
            out = await router.generate(GenerateParams(prompt=f"{inp.goal}\n{context}"), phase="planning")
            yield json.dumps({"event":"final","data":out})
        
        yield json.dumps({"event":"done","elapsed_ms": int((time.perf_counter()-start)*1000)})

    return StreamingResponse(event_gen(), media_type="text/event-stream")
```

---

## 7. Update Makefile

**File:** `Makefile`

Add recipe ingestion helper:

```makefile
.PHONY: up down logs migrate autogen seed seed_context ingest_recipes

up: ; docker compose up -d --build
down: ; docker compose down
logs: ; docker compose logs -f api
migrate: ; docker compose exec api alembic upgrade head
autogen: ; docker compose exec api alembic revision --autogenerate -m "auto"
seed: ; docker compose exec api python -m scripts.seed
seed_context: ; docker compose exec api python -m scripts.seed_context
ingest_recipes: ; docker compose exec api python -m gateway.rag.ingest
```

---

## 8. Sanity Checks & Testing

> **Important:** You must set `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` in your `.env` (or host environment) before running ingestion and streaming. The embedding step uses OpenAI; planning/synthesis use Anthropic/OpenAI per environment config.

### Build and Initialize

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_context
docker compose exec api python -m gateway.rag.ingest
```

### Test Health Endpoint

```bash
curl -s localhost:8000/v1/health
```

**Expected:** `{"status":"ok"}`

### Test Meals Planning Stream

```bash
curl -N -X POST localhost:8000/v1/assist/stream \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"goal":"Plan dinners next week kid-friendly, avoid nuts","mode":"meals"}'
```

### Expected SSE Events

1. **context** → Includes your seeded household preferences
2. **token** → "Planning..." message
3. **tool_call** → `fetch_recipes` with query args
4. **tool_result** → Recipe count returned
5. **tool_call** → `consolidate_groceries` invocation
6. **tool_result** → List of aisles
7. **final** → JSON object with:
   - `query`: Generated search query
   - `plan_text`: AI-generated meal outline
   - `grocery`: Consolidated grocery list by aisle
8. **done** → Elapsed time in milliseconds

---

## Summary

✅ Real OpenAI and Anthropic providers integrated  
✅ RAG system with pgvector for recipe embeddings  
✅ Typed tools with Pydantic schemas (fetch_recipes, consolidate_groceries)  
✅ Simple planner orchestrates tools for meal planning  
✅ Streaming responses with real-time tool call events  
✅ Seed data and ingestion scripts ready  

## Architecture Highlights

### Model Router
- Supports multiple providers (OpenAI, Anthropic)
- Phase-based model selection (planning vs synthesis)
- Async embedding generation for RAG

### RAG Pipeline
- Embeds recipe documents with OpenAI
- Stores vectors in PostgreSQL with pgvector
- Semantic search using cosine similarity

### Tool System
- Pydantic-based input/output schemas
- Composable tool functions
- Dietary filter support

### Planner
- Multi-step orchestration
- Streams events to client in real-time
- Combines retrieval + synthesis

---

## Next Steps

**Step 4** will add:
- **Policy engine** with safety pre/post filters
- **Per-domain allowlists** for content filtering
- **Budget enforcement** and retry logic in ModelRouter
- **Additional tools** (schedule_chores, suggest_routine)
- **iOS SSE client** hookup for real-time updates

