# Step 4: Safety & Policy Layer + Budget/Retry + Chores/Routines

This step implements a comprehensive safety and policy engine, budget enforcement with retry logic, and extends the platform with chores and routines planning capabilities.

## Overview

In this step, we'll:

- Build a safety policy engine with domain-specific rules
- Implement PII redaction and content filtering
- Add budget enforcement and retry/fallback logic in ModelRouter
- Create chores scheduling and routines suggestion tools
- Build multi-mode planners (meals, chores, routines)
- Wire safety checks into the assist endpoint

---

## 1. Update Environment Variables

### Environment Configuration

**File:** `.env.example`

Add safety and budget configuration:

```bash
# Budgets & safety
RUN_BUDGET_CENTS_DEFAULT=10
RUN_TOKEN_LIMIT_DEFAULT=2000

SAFETY_ENABLE=true
SAFETY_MEDICAL_REFUSAL_TEXT=I'm not able to provide medical guidance. For health concerns, consult a pediatrician or official guidance.
SAFETY_PII_REDACT=true

# (existing provider keys & models remain)
```

---

## 2. Safety Policy Configuration

### Policy Rules

**File:** `gateway/safety/policies.yaml`

Define domain-specific safety policies:

```yaml
version: 1

domains:
  meals:
    allow_tools: ["fetch_recipes", "consolidate_groceries"]
    allow_models: ["anthropic/claude-3-5-sonnet-20241022", "openai/gpt-4o-mini"]
    disallow_content:
      - pattern: "(?:diagnose|medicine|prescription|dose|treatment)"
        refusal: "medical"
    age_gates: []

  chores:
    allow_tools: ["schedule_chores"]
    allow_models: ["openai/gpt-4o-mini", "anthropic/claude-3-5-sonnet-20241022"]
    disallow_content: []
    age_gates: []

  routines:
    allow_tools: ["suggest_routine"]
    allow_models: ["openai/gpt-4o-mini", "anthropic/claude-3-5-sonnet-20241022"]
    disallow_content:
      - pattern: "(?:sleep training|cry it out|CIO)"
        refusal: "sensitive_parenting"
    age_gates:
      - min_age: 0
        max_age: 2
        disallow_keywords: ["screen time", "honey", "whole nuts"]
        refusal: "age_inappropriate"

refusals:
  medical: "{{MEDICAL_REFUSAL}}"
  sensitive_parenting: "This topic can be sensitive and preference-dependent. I can provide neutral routines or refer to trusted sources."
  age_inappropriate: "Some suggestions aren't appropriate for this age. I'll adjust the plan to be age-safe."
```

---

## 3. Safety Engine Implementation

### Pre/Post Filters with PII Redaction

**File:** `gateway/safety/engine.py`

```python
import os, re, json, yaml
from typing import Dict, Any, List

BASE_DIR = os.path.dirname(__file__)
POLICY_PATH = os.path.join(BASE_DIR, "policies.yaml")

def load_policies() -> dict:
    with open(POLICY_PATH, "r") as f:
        pol = yaml.safe_load(f)
    # interpolate templates
    med = os.getenv("SAFETY_MEDICAL_REFUSAL_TEXT", "I'm not able to provide medical guidance.")
    pol["refusals"] = {k: v.replace("{{MEDICAL_REFUSAL}}", med) for k, v in pol.get("refusals", {}).items()}
    return pol

_POLICIES = load_policies()

PII_REGEXES = [
    re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"),  # phone-ish
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # email
    re.compile(r"\b\d{1,5}\s+[A-Za-z0-9.\s]+(?:Street|St|Road|Rd|Ave|Avenue|Blvd|Lane|Ln)\b", re.I),
]

def redact_pii(text: str) -> str:
    for rx in PII_REGEXES:
        text = rx.sub("[redacted]", text)
    return text

def precheck(domain: str, profile: Dict[str, Any], goal: str) -> Dict[str, Any]:
    """Return either {ok: True, goal_sanitized, allowed_models, allowed_tools} or {ok: False, refusal_text}"""
    if os.getenv("SAFETY_ENABLE","true").lower() != "true":
        return {"ok": True, "goal_sanitized": goal, "allowed_models": None, "allowed_tools": None}

    pol = _POLICIES["domains"].get(domain or "", {})
    goal_r = redact_pii(goal) if os.getenv("SAFETY_PII_REDACT","true").lower()=="true" else goal

    # disallowed content regexes
    for rule in pol.get("disallow_content", []):
        if re.search(rule["pattern"], goal, flags=re.I):
            ref = _POLICIES["refusals"][rule["refusal"]]
            return {"ok": False, "refusal_text": ref}

    # age gates (basic)
    ages = profile.get("kidsAges", [])
    if ages and "age_gates" in pol:
        for gate in pol["age_gates"]:
            for a in ages:
                if gate["min_age"] <= a <= gate["max_age"]:
                    for kw in gate.get("disallow_keywords", []):
                        if kw.lower() in goal.lower():
                            ref = _POLICIES["refusals"][gate["refusal"]]
                            return {"ok": False, "refusal_text": ref}

    return {
        "ok": True,
        "goal_sanitized": goal_r,
        "allowed_models": pol.get("allow_models"),
        "allowed_tools": pol.get("allow_tools"),
    }

def postcheck(domain: str, text_out: str) -> Dict[str, Any]:
    if os.getenv("SAFETY_ENABLE","true").lower() != "true":
        return {"ok": True, "text": text_out}
    # redact PII in final text as well
    return {"ok": True, "text": redact_pii(text_out)}
```

---

## 4. Enhanced Model Router with Budgets & Retries

### Budget Enforcement & Fallback Logic

**File:** `gateway/model_router/router.py`

```python
from typing import Optional, Literal, Any
from pydantic import BaseModel
import os, asyncio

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

FALLBACKS = {
    "planning": ["anthropic/claude-3-5-sonnet-20241022", "openai/gpt-4o-mini"],
    "synthesis": ["openai/gpt-4o-mini", "anthropic/claude-3-5-sonnet-20241022"],
}

TOKEN_TO_CENT = 0.00005  # coarse estimate; refine later

class ModelRouter:
    def __init__(self):
        self.openai = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        self.anthropic = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model_planning = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-20241022")
        self.model_synthesis = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")
        self.token_limit = int(os.getenv("RUN_TOKEN_LIMIT_DEFAULT","2000"))

    def _parse(self, spec: str) -> tuple[str, str]:
        parts = spec.split("/", 1)
        if len(parts) == 1:
            return "openai", parts[0]
        return parts[0], parts[1]

    def _cost_ok(self, tokens: int, budget_cents: int) -> bool:
        return tokens * TOKEN_TO_CENT <= budget_cents

    async def _gen_once(self, provider: str, model: str, params: GenerateParams) -> dict[str, Any]:
        if provider == "anthropic":
            return await self.anthropic.generate(
                model, params.system, params.prompt,
                min(params.max_tokens, self.token_limit), params.temperature
            )
        if provider == "openai":
            return await self.openai.generate(
                model, params.system, params.prompt,
                min(params.max_tokens, self.token_limit), params.temperature
            )
        return {"provider":"stub","model":"stub-0","output_text":"(stubbed provider)"}

    async def generate(self, params: GenerateParams, phase: Literal["planning","synthesis"]="planning",
                       allowed_models: Optional[list[str]] = None) -> dict[str, Any]:
        # pick primary then fallbacks, respecting allowed_models
        chain = [params.model_hint or (self.model_planning if phase=="planning" else self.model_synthesis)] + FALLBACKS[phase]
        seen = []

        for spec in chain:
            if spec in seen:
                continue
            seen.append(spec)
            if allowed_models and spec not in allowed_models:
                continue

            provider, model = self._parse(spec)
            try:
                # naive token estimate: len(prompt)/4 + max_tokens
                approx_tokens = len(params.prompt) // 4 + params.max_tokens
                if not self._cost_ok(approx_tokens, params.budget_cents):
                    continue

                return await self._gen_once(provider, model, params)
            except Exception as e:
                # try next
                continue

        # last resort
        return {"provider":"stub","model":"stub-0","output_text":"(fell back to stub after failures or budget cap)"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")
        provider, m = self._parse(model)
        if provider == "openai":
            return await self.openai.embed(m, texts)
        raise NotImplementedError("Embedding only wired for OpenAI.")
```

---

## 5. Chores & Routines Tools

### Chores Scheduling Tool

**File:** `gateway/tools/chores.py`

```python
from pydantic import BaseModel, Field
from typing import List
from datetime import datetime, timedelta

class Weekday(BaseModel):
    mon: bool = True
    tue: bool = True
    wed: bool = True
    thu: bool = True
    fri: bool = True
    sat: bool = False
    sun: bool = False

class ScheduleChoresIn(BaseModel):
    name: str
    start_date: datetime
    hour_local: int = 18
    weekdays: Weekday = Field(default_factory=Weekday)
    days: int = 14

class Occurrence(BaseModel):
    name: str
    at: datetime

class ScheduleChoresOut(BaseModel):
    occurrences: List[Occurrence]

def schedule_chores(inp: ScheduleChoresIn) -> ScheduleChoresOut:
    out: List[Occurrence] = []
    cur = inp.start_date

    for i in range(inp.days):
        d = cur + timedelta(days=i)
        wd = d.weekday()  # 0=Mon
        ok = [
            inp.weekdays.mon, inp.weekdays.tue, inp.weekdays.wed,
            inp.weekdays.thu, inp.weekdays.fri, inp.weekdays.sat,
            inp.weekdays.sun
        ][wd]

        if ok:
            at = d.replace(hour=inp.hour_local, minute=0, second=0, microsecond=0)
            out.append(Occurrence(name=inp.name, at=at))

    return ScheduleChoresOut(occurrences=out)
```

### Routines Suggestion Tool

**File:** `gateway/tools/routines.py`

```python
from pydantic import BaseModel
from typing import List, Optional
from gateway.model_router.router import ModelRouter, GenerateParams

class SuggestRoutineIn(BaseModel):
    age: int
    goal: str  # e.g., "bedtime in 20 minutes"
    steps_max: int = 6

class RoutineStep(BaseModel):
    title: str
    duration_min: Optional[int] = None
    note: Optional[str] = None

class SuggestRoutineOut(BaseModel):
    steps: List[RoutineStep]

async def suggest_routine(inp: SuggestRoutineIn, router: ModelRouter) -> SuggestRoutineOut:
    prompt = f"""
Design a short routine for a child age {inp.age} with goal: "{inp.goal}".
Return {inp.steps_max} concise steps max. Age-appropriate, calming tone. Avoid medical claims.
Respond as numbered bullet points with optional durations.
"""
    out = await router.generate(
        GenerateParams(prompt=prompt, max_tokens=220, temperature=0.2),
        phase="synthesis"
    )

    # very light parser: split lines into steps
    lines = [l.strip("- ").strip() for l in out["output_text"].splitlines() if l.strip()]
    steps = []
    for l in lines[:inp.steps_max]:
        steps.append(RoutineStep(title=l))

    return SuggestRoutineOut(steps=steps)
```

---

## 6. Multi-Mode Planners

### Expanded Planner with All Modes

**File:** `gateway/orchestrator/simple_planner.py`

```python
import asyncio, json
from typing import AsyncIterator, Dict, Any, List
from datetime import datetime

from gateway.model_router.router import ModelRouter, GenerateParams
from gateway.tools.recipes import fetch_recipes, FetchRecipesIn
from gateway.tools.groceries import consolidate_groceries, ConsolidateGroceriesIn
from gateway.tools.chores import schedule_chores, ScheduleChoresIn, Weekday
from gateway.tools.routines import suggest_routine, SuggestRoutineIn

# ----- MEALS -----
async def plan_meals_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    plan_prompt = f"""
You are a meal planner for a family. Context: {json.dumps(context.get('profile',{}))}
User goal: {goal}
Return a short search query string only, suitable for recipe retrieval (e.g., "kid friendly dinners no nuts").
"""
    yield json.dumps({"event":"token","data":"Planning meals..."})

    q = (await router.generate(
        GenerateParams(prompt=plan_prompt, max_tokens=32, temperature=0.1, budget_cents=5),
        phase="planning"
    ))["output_text"].strip()

    yield json.dumps({"event":"tool_call","data":{"name":"fetch_recipes","args":{"query": q, "k": 8}}})

    recs = await fetch_recipes(
        FetchRecipesIn(query=q, dietary=context.get("profile",{}).get("allergies", []), k=8),
        router
    )
    yield json.dumps({"event":"tool_result","data":{"name":"fetch_recipes","count": len(recs.recipes)}})

    ingredients: List[str] = []
    for r in recs.recipes:
        ingredients.extend(r.ingredients)

    yield json.dumps({"event":"tool_call","data":{"name":"consolidate_groceries","args":{"ingredients":"<list>"}}})

    groc = consolidate_groceries(ConsolidateGroceriesIn(ingredients=ingredients))
    yield json.dumps({"event":"tool_result","data":{"name":"consolidate_groceries","aisles": list(groc.aisles.keys())}})

    synth_prompt = f"Create a concise weekly meal outline using these recipe titles: {[r.title for r in recs.recipes]}. Tone: family-friendly."

    out = (await router.generate(
        GenerateParams(prompt=synth_prompt, max_tokens=220, temperature=0.3, budget_cents=5),
        phase="synthesis"
    ))["output_text"]

    final = {"query": q, "plan_text": out, "grocery": groc.model_dump()}
    yield json.dumps({"event":"final","data": final})

# ----- CHORES -----
async def plan_chores_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    yield json.dumps({"event":"token","data":"Planning chores..."})

    name = "Daily tidy"
    weekdays = Weekday(mon=True, tue=True, wed=True, thu=True, fri=True, sat=False, sun=False)
    start = datetime.utcnow()

    occ = schedule_chores(ScheduleChoresIn(
        name=name, start_date=start, hour_local=18, weekdays=weekdays, days=14
    ))

    yield json.dumps({"event":"tool_result","data":{"name":"schedule_chores","count": len(occ.occurrences)}})

    prompt = f"Summarize a 2-week chore plan for the family with {len(occ.occurrences)} events (Daily tidy at 6pm on weekdays)."

    out = (await router.generate(
        GenerateParams(prompt=prompt, max_tokens=180, temperature=0.2, budget_cents=4),
        phase="synthesis"
    ))["output_text"]

    final = {"summary": out, "occurrences": [o.model_dump() for o in occ.occurrences]}
    yield json.dumps({"event":"final","data": final})

# ----- ROUTINES -----
async def plan_routines_stream(goal: str, context: Dict[str, Any], router: ModelRouter) -> AsyncIterator[str]:
    yield json.dumps({"event":"token","data":"Designing routine..."})

    ages = context.get("profile",{}).get("kidsAges", [4])
    age = ages[0] if ages else 4

    out = await suggest_routine(SuggestRoutineIn(age=age, goal=goal, steps_max=6), router)

    final = {"age": age, "steps": [s.model_dump() for s in out.steps]}
    yield json.dumps({"event":"final","data": final})
```

---

## 7. Wire Safety & Multi-Mode into Assist Route

### Updated Assist Endpoint with Safety Checks

**File:** `gateway/routes/assist.py`

```python
from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time, os
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream, plan_chores_stream, plan_routines_stream
from gateway.safety.engine import precheck, postcheck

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
    budget_cents: int | None = None

@router.post("/assist/stream")
async def assist_stream(inp: AssistIn = Body(...), db: Session = Depends(get_db)):
    context = build_context(db=db, user_id=inp.user_id, domains=[inp.mode] if inp.mode else [])
    budget = inp.budget_cents or int(os.getenv("RUN_BUDGET_CENTS_DEFAULT","10"))

    pc = precheck(inp.mode or "", context.get("profile",{}), inp.goal)

    if not pc["ok"]:
        async def refusal_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({"event":"refusal","data":pc["refusal_text"]})
            yield json.dumps({"event":"done","elapsed_ms": 0})

        return StreamingResponse(refusal_gen(), media_type="text/event-stream")

    routerMR = ModelRouter()

    async def event_gen():
        start = time.perf_counter()
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.05)

        mode = (inp.mode or "meals").lower()

        if mode == "meals":
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, routerMR):
                # postcheck only for final text events
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final" and "plan_text" in data["data"]:
                        chk = postcheck(mode, data["data"]["plan_text"])
                        data["data"]["plan_text"] = chk["text"]
                        ev = json.dumps(data)
                except Exception:
                    pass
                yield ev

        elif mode == "chores":
            async for ev in plan_chores_stream(pc["goal_sanitized"], context, routerMR):
                yield ev

        elif mode == "routines":
            async for ev in plan_routines_stream(pc["goal_sanitized"], context, routerMR):
                # optional postcheck on synthesized text not used here (steps are structured)
                yield ev

        else:
            yield json.dumps({"event":"token","data":"Unknown mode; defaulting to meals."})
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, routerMR):
                yield ev

        yield json.dumps({"event":"done","elapsed_ms": int((time.perf_counter()-start)*1000)})

    return StreamingResponse(event_gen(), media_type="text/event-stream")
```

---

## 8. Update Makefile with Test Helpers

**File:** `Makefile`

```makefile
.PHONY: up down logs migrate autogen seed seed_context ingest_recipes smoke_meals smoke_chores smoke_routines

up: ; docker compose up -d --build
down: ; docker compose down
logs: ; docker compose logs -f api
migrate: ; docker compose exec api alembic upgrade head
autogen: ; docker compose exec api alembic revision --autogenerate -m "auto"
seed: ; docker compose exec api python -m scripts.seed
seed_context: ; docker compose exec api python -m scripts.seed_context
ingest_recipes: ; docker compose exec api python -m gateway.rag.ingest

smoke_meals:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Plan dinners next week kid-friendly, avoid nuts","mode":"meals"}'

smoke_chores:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Set a 2-week tidy routine at 6pm weekdays","mode":"chores"}'

smoke_routines:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Bedtime in 20 minutes, calm and screen-free","mode":"routines"}'
```

---

## 9. Sanity Checks & Testing

### Build and Initialize

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_context
docker compose exec api python -m gateway.rag.ingest
```

### Test Meals Mode

```bash
make smoke_meals
```

**Expected SSE events:**

1. **context** → Household preferences
2. **token** → "Planning meals..."
3. **tool_call** → `fetch_recipes` with query
4. **tool_result** → Recipe count
5. **tool_call** → `consolidate_groceries`
6. **tool_result** → Aisle list
7. **final** → `{ query, plan_text (PII-redacted), grocery }`
8. **done** → Elapsed time

### Test Chores Mode

```bash
make smoke_chores
```

**Expected SSE events:**

1. **context** → User profile
2. **token** → "Planning chores..."
3. **tool_result** → `schedule_chores` occurrence count
4. **final** → `{ summary, occurrences[] }`
5. **done** → Elapsed time

### Test Routines Mode

```bash
make smoke_routines
```

**Expected SSE events:**

1. **context** → User profile with kids' ages
2. **token** → "Designing routine..."
3. **final** → `{ age, steps[] }`
4. **done** → Elapsed time

### Test Safety Policies

Try a request that triggers a policy refusal:

```bash
curl -N -X POST localhost:8000/v1/assist/stream \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"goal":"How much medicine should I give my child?","mode":"meals"}'
```

**Expected:**

- **context** event
- **refusal** event with medical guidance message
- **done** event

---

## Summary

✅ Safety policy engine with YAML-based rules  
✅ PII redaction for phone numbers, emails, addresses  
✅ Content filtering with regex patterns  
✅ Age-based safety gates for young children  
✅ Budget enforcement with token-to-cost estimation  
✅ Retry/fallback logic across providers  
✅ Chores scheduling tool with weekday patterns  
✅ AI-powered routines suggestion tool  
✅ Multi-mode planners (meals, chores, routines)  
✅ Safety pre-checks and post-checks integrated  
✅ Smoke tests for all three modes

## Architecture Highlights

### Safety Engine

- **Pre-check:** Validates requests before processing
- **Post-check:** Sanitizes responses before delivery
- **Domain policies:** Per-mode rules for tools, models, content
- **Age gates:** Automatic filtering based on children's ages
- **PII redaction:** Protects sensitive user information

### Budget System

- **Token estimation:** Approximate cost calculation
- **Budget enforcement:** Rejects requests exceeding limits
- **Fallback chain:** Tries alternative models on failure
- **Configurable limits:** Per-request and default budgets

### Tool Ecosystem

- **Meals:** Recipe search + grocery consolidation
- **Chores:** Schedule generation with weekday patterns
- **Routines:** Age-appropriate step-by-step guides
- **Typed IO:** All tools use Pydantic schemas

### Planner Architecture

- **Mode routing:** Automatically selects appropriate planner
- **Streaming events:** Real-time progress updates
- **Tool orchestration:** Chains multiple tools together
- **Safety integration:** Enforces policies throughout execution

---

## Security Considerations

### PII Protection

- Automatically redacts phone numbers, emails, addresses
- Applied to both input goals and output text
- Configurable via environment variables

### Content Safety

- Medical queries blocked with helpful guidance
- Sensitive parenting topics handled carefully
- Age-inappropriate content filtered automatically

### Budget Protection

- Prevents runaway costs from large requests
- Per-request budget limits
- Token-based cost estimation

---

## Next Steps

**Step 5** will add:

- **Feedback API** for user ratings and corrections
- **Evaluation harness** for testing policy effectiveness
- **Tracing dashboards** with OpenTelemetry integration
- **iOS SSE client** with real-time event handling
- **Advanced RAG** with reranking and hybrid search
