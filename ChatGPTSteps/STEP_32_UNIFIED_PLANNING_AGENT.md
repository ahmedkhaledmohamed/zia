# Step 32: Unified Planning Orchestrator & Intent-Aware Pipeline

In this step we consolidate the planning logic into a **single orchestrator-driven pipeline**:

- All user requests go through `ParentingOrchestrator`, which:
  - Classifies intent (meals, routines, chores, generic).
  - Uses the **profile + memory context** from Step 31.
  - Routes to specialized agents (`MealPlannerAgent`, `RoutineAgent`, `ChoresAgent`, `GenericParentingAgent`).
- `/v1/assist/stream` becomes a thin, stable façade over this unified pipeline.

The goal is to make the system easier to evolve (new intents, tools, agents) while keeping the API simple for iOS.

---

## 1. Current State (After Step 31)

Backend:

- `gateway/gateway/routes/assist.py`
  - `/v1/assist/stream`:
    - Builds `context` via `build_context(user_id, domains=...)`.
    - Runs safety guardrails, quotas, experiments, cost tracking.
    - Instantiates `ParentingOrchestrator(db)` and calls `orchestrator.run(...)`.
    - Streams back `"context"`, `"token"`, `"final"`, `"done"`, and optional `"error"` / `"quota_exceeded"` / `"refusal"` events.
- `gateway/gateway/agents/orchestrator.py`
  - `ParentingOrchestrator`:
    - Uses `classify_intent(prompt, context)` to choose between:
      - `MealPlannerAgent`
      - `RoutineAgent`
      - `ChoresAgent`
      - `GenericParentingAgent`
    - Passes `profile` and `context` into the selected agent.

Agents:

- `MealPlannerAgent`, `RoutineAgent`, `ChoresAgent`, `GenericParentingAgent`
  - Each has its own internal planning + synthesis prompt logic.
  - Step 31 made them **profile-aware** and memory-aware.

This step focuses on **formalizing and tightening** this orchestrator pipeline, not adding new endpoints.

---

## 2. Intent Classification – Single Entry Point

**File:** `gateway/gateway/agents/intent.py`

We standardize intents and make the classifier robust and testable.

### 2.1 Intent Enum & Constants

Define canonical intent labels:

- `"meal_planning"`
- `"routines"`
- `"chores"`
- `"generic"`

The classifier should:

- Prefer explicit `mode` from the request when present (`meals`, `routines`, `chores`).
- Fall back to LLM-based classification using:
  - User goal text.
  - Profile context (kids ages, schedule).

### 2.2 Classifier Contract

`classify_intent(prompt: str, context: dict, mode_hint: str | None = None) -> str`

- Inputs:
  - `prompt`: sanitized user goal (after safety precheck).
  - `context`: full context (profile + memories).
  - `mode_hint`: optional `inp.mode` from the client (`"meals"`, `"routines"`, `"chores"`).
- Behavior:
  - If `mode_hint` is provided and valid, map directly:
    - `"meals" → "meal_planning"`, `"routines" → "routines"`, `"chores" → "chores"`.
  - Otherwise, use a lightweight LLM call or heuristic:
    - “dinner”, “lunch”, “grocery” → `meal_planning`
    - “bedtime”, “routine”, “sleep” → `routines`
    - “chores”, “cleaning”, “laundry” → `chores`
    - Everything else → `generic`.

Update `ParentingOrchestrator.run()` to pass `mode_hint` based on the original request.

---

## 3. Unified Orchestrator Contract

**File:** `gateway/gateway/agents/orchestrator.py`

We formalize the orchestrator’s IO shape so all agents conform.

### 3.1 Orchestrator Input

```python
async def run(
    self,
    user_id: int,
    prompt: str,
    context: dict[str, Any],
    mode_hint: str | None = None,
) -> dict[str, Any]:
    ...
```

Where:

- `prompt` is the sanitized user goal (after safety).
- `context` contains:
  - `profile`: canonical profile from `build_context`.
  - `memories`: domain-scoped memories.
  - `domains`: hints about the domain (if any).
- `mode_hint` is the optional `inp.mode` from the API.

### 3.2 Orchestrator Output Envelope

All agents must return a consistent envelope:

```python
{
  "text": str,       # primary natural-language answer
  "usage": {
    "input_tokens": int,
    "output_tokens": int,
    "total_tokens": int,
  },
  "cost_usd": float,
  "meta": {
    "intent": "meal_planning" | "routines" | "chores" | "generic",
    "agent": "meal_planner" | "routine" | "chores" | "generic_parenting",
    "artifact": {
      "type": "meal_plan" | "bedtime_routine" | "chore_schedule" | null,
      "payload": dict | None
    },
    "debug": {...}   # optional planner/synthesis metadata
  }
}
```

Implementation:

- Update each agent’s `run()` to:
  - Always include `usage` and `cost_usd` in their result.
  - Attach an `artifact` meta block when they can produce a structured payload (see below).
- Update `ParentingOrchestrator.run()` to:
  - Set `meta.intent` and `meta.agent` on the response.
  - Ensure `usage` is present, even if an agent omits it (fallback to zeros).

---

## 4. Structured Artifact Payloads (Without Auto-Saving)

We want the orchestrator to produce **artifact-ready payloads**, while leaving the act of saving to the client or a separate step.

### 4.1 Meal Planner

`MealPlannerAgent.run()` should:

- Continue returning human-readable `text` (full plan).
- Additionally include an `artifact` payload in `meta`:

```python
result["meta"]["artifact"] = {
  "type": "meal_plan",
  "payload": {
    "plan_text": <same as text or slightly structured>,
    "grocery": {...},   # aisles structure if available
    "meals": [...],     # optional structured meals array
  },
}
```

No automatic saving in this step—iOS still triggers `POST /v1/artifacts` when the user taps “Save”.

### 4.2 Routine Agent

`RoutineAgent.run()`:

```python
result["meta"]["artifact"] = {
  "type": "bedtime_routine",
  "payload": {
    "plan_text": ...,
    "steps": [...],
    "total_duration": int | None,
  },
}
```

### 4.3 Chores Agent (Preview for Step 33)

`ChoresAgent.run()` should be designed to output:

```python
result["meta"]["artifact"] = {
  "type": "chore_schedule",
  "payload": {
    "plan_text": ...,
    "days": [
      {
        "date" or "label": "Monday",
        "tasks": [
          {"title": "Vacuum living room", "assignee": "Alex", "duration_minutes": 10},
          ...
        ]
      },
      ...
    ]
  },
}
```

---

## 5. `/v1/assist/stream` – Thin, Stable Façade

**File:** `gateway/gateway/routes/assist.py`

We lock in `/v1/assist/stream` as the **only external entrypoint** for assistance, delegating all internal variation to the orchestrator.

### 5.1 API Contract (No Breaking Changes)

Input (`AssistIn`):

- `user_id: int`
- `goal: str`
- `mode: str | None` – optional hint: `"meals" | "chores" | "routines"`.
- `budget_cents: int | None`

Output stream events (unchanged shape):

- First: `"context"` event
- Optional: `"token"` progress events
- Then one of:
  - `"final"` with `{"plan_text": str, "meta": {...}}`
  - `"refusal"`, `"quota_exceeded"`, `"error"`
- Finally: `"done"` with `elapsed_ms`

### 5.2 Wiring to Orchestrator

Inside `assist_stream`:

- Build `context` via `build_context` (already done in Step 31), with domains based on `inp.mode`.
- Pass `mode_hint=inp.mode` into `ParentingOrchestrator.run`.
- Consume the orchestrator result:
  - Run `postcheck` with `mode = result["meta"].get("intent", inp.mode or "generic")`.
  - Use `final_text` to populate `"plan_text"` in the `"final"` event.
  - Store `meta` as-is for the client.
- Use `result["usage"]` and `result["cost_usd"]` (if present) to:
  - Populate `router_instance` token counts for metrics/cost.
  - Compute `cost_cents` (fallback to existing heuristic if missing).

No special-casing by mode in the route handler—the orchestrator handles differences.

---

## 6. Metrics, Logging & Eval Hooks

We make sure the orchestrator is visible in observability:

- **Metrics:**
  - Add Prometheus counters/gauges for:
    - `agent_intents_total{intent=...,agent=...}` – count of runs per intent/agent.
  - Optional: include intent in `run_metrics.model_meta`.

- **Logging:**
  - Structured application logs should include:
    - `intent`, `agent_name`, `user_id`, `duration_ms`, `cost_cents`.

- **Evals:**
  - Ensure the eval harness (`eval/run_eval.py`) records:
    - `intent` and `agent` from `result.meta` into each eval record.
  - This allows per-intent quality slices (meals vs routines vs chores vs generic).

---

## 7. Testing & Backwards Compatibility

### 7.1 Functional Tests

- Add/extend tests for:
  - Intent classification (`classify_intent`) given:
    - Explicit `mode_hint`.
    - Various natural-language prompts.
  - Orchestrator:
    - Correct agent selection per intent.
    - Proper shaping of output envelope (including `meta.intent` and `meta.agent`).

### 7.2 End-to-End

- Existing end-to-end smoke tests (`tests/smoke_end_to_end.py`) for `/v1/assist/stream` should continue to pass without changes to their expectations.
- Manually test:
  - Meals request without `mode` → still routes to meal planner based on text.
  - Routine request with `mode="routines"` → forced to routine agent even if text is ambiguous.

### 7.3 Non-Goals for This Step

- Do **not** automatically save artifacts to the database—that remains a user action (via `/v1/artifacts` from iOS).
- Do **not** introduce new public endpoints.

---

## 8. Definition of Done

- **Intent classification**
  - `classify_intent` accepts an optional `mode_hint` and returns one of the canonical intents.
  - Orchestrator uses both `mode_hint` and prompt/context to select an agent.

- **Unified orchestrator**
  - `ParentingOrchestrator.run` accepts `(user_id, prompt, context, mode_hint)` and returns the standardized envelope with `meta.intent` and `meta.agent`.

- **Agents**
  - All core agents (`MealPlannerAgent`, `RoutineAgent`, `ChoresAgent`, `GenericParentingAgent`) conform to the output envelope and populate `meta.artifact` when they can.

- **Assist route**
  - `/v1/assist/stream` relies solely on the orchestrator for business logic, keeping only:
    - Safety, quota, experiments, cost tracking, SSE streaming.
  - No mode-specific branching beyond building `domains` and `mode_hint`.

- **Observability & evals**
  - Metrics, logs, and eval outputs include `intent` and `agent` so you can slice performance and cost by workflow.

With Step 32 complete, the backend has a clean, extensible **intent → agent → artifact** pipeline that supports new features (chores, daily briefing, pantry planner) without changing the public API surface.


