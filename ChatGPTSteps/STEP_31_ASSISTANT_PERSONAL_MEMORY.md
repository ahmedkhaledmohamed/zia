# Step 31: Assistant Personal Memory & Profile-Aware Planning

In this step we teach the assistant to **actually use what it knows about the family**—not just store it.

- Meal plans, bedtime routines, and (soon) chores are tailored using:
  - Household profile (kids, ages, allergies, cuisines, bedtimes).
  - Long‑term memories (facts, preferences, past successes/failures).
- Agents read from a unified **profile + memory context** so the product feels like “it knows our family.”

This builds directly on:

- Step 17: Personalization & memory scaffolding (`user_profiles`, `user_memories`, `context/builder.py`).
- Step 30: Household Profiles UI + structured profile JSON from iOS.

---

## 1. Context Builder – Canonical Profile & Memory View

The context builder already aggregates profile + memories:

**File:** `gateway/gateway/context/builder.py`

```python
def build_context(db: Session, user_id: int, domains: list[str] | None = None) -> Dict[str, Any]:
    """
    Build context from user profile, memories, and household preferences.
    """
    # Loads profile via get_or_create_profile(user_id)
    # Adds profile.household / pantry / schedule / preferences
    # Adds recent memories (facts, preferences, summaries)
```

### 1.1 Normalize Profile Shape

We standardize the shape of the `context["profile"]` object so agents see a stable contract:

```json
{
  "household": {
    "adults": [...],
    "kids": [
      {
        "name": "Liam",
        "age_years": 4,
        "bedtime": "20:00"
      }
    ]
  },
  "preferences": {
    "diet": {
      "allergies": ["eggs"],
      "avoid_ingredients": ["mushrooms"],
      "preferred_cuisines": ["italian"],
      "diet_style": "flexitarian"
    }
  },
  "schedule": {
    "bedtime": {
      "weekday": "20:00",
      "weekend": "20:30",
      "wind_down_minutes": 30
    }
  }
}
```

Implementation:

- In `build_context`, after loading `prof = get_or_create_profile(user_id)`:
  - Ensure `household` has `kids` (not `children`) with `age_years`.
  - Move legacy fields into this canonical format if present.
  - Nest diet info under `preferences["diet"]`.

We keep backwards compatibility (don’t break existing keys), but agents read the **canonical** structure.

### 1.2 Domain‑Scoped Context

`build_context` already accepts `domains: list[str] | None`.  
We’ll use this to **filter memories** so each agent sees only relevant ones:

- For meals: `domains=["meals"]` → focus on food preferences, liked/failed recipes.
- For routines: `domains=["routines"]` → bedtime successes, soothing activities, triggers.

Implementation sketch:

- Extend `query_memories` calls to:
  - Optionally filter by `key_prefix` (e.g., `meals/` vs `routines/`).
  - Populate `context["memories"]` with only those items when `domains` is set.

---

## 2. Agents – Reading Profile & Memories

We update each core agent to **explicitly consume** the new context.

### 2.1 MealPlannerAgent

**File:** `gateway/gateway/agents/meal_agent.py`

Current `run()` signature:

```python
async def run(
    self,
    user_id: int,
    prompt: str,
    profile: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
```

#### 2.1.1 Extract Canonical Fields

Replace ad‑hoc `household` and `preferences` parsing with canonical fields:

- Kids:

```python
kids = profile.get("household", {}).get("kids", [])
ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]
```

- Diet:

```python
diet = profile.get("preferences", {}).get("diet", {})
allergies = diet.get("allergies", [])
avoid_ingredients = diet.get("avoid_ingredients", [])
preferred_cuisines = diet.get("preferred_cuisines", [])
diet_style = diet.get("diet_style")
```

#### 2.1.2 Use Memories in Planning Prompt

Pull relevant memories from `context["memories"]`:

```python
liked_meals = []
disliked_meals = []
for m in context.get("memories", []):
    if m["kind"] == "preference":
        val = m["value"]
        if val.get("domain") == "meals":
            if val.get("sentiment") == "like":
                liked_meals.append(val.get("item"))
            elif val.get("sentiment") == "dislike":
                disliked_meals.append(val.get("item"))
```

Embed this into the planning prompt (`planning_user`) so the model:

- Avoids known failures.
- Reuses hits, with variety constraints.

Example fragment:

```text
Kids: ages [4], allergies: ["eggs"]
Diet style: flexitarian
Preferred cuisines: ["italian"]

Previously liked meals: Margherita pizza, Lentil soup
Previously disliked meals: Spicy curry
```

### 2.2 RoutineAgent

**File:** `gateway/gateway/agents/routine_agent.py`

Align routine planning with profile:

- Pull kids and their ages (`household.kids`).
- Use `schedule.bedtime.weekday/weekend` and `wind_down_minutes` when proposing routine duration and final target time.
- Use memories:
  - Soothing activities that worked (e.g., “singing”, “reading”).
  - Triggers to avoid (e.g., “roughhousing before bed”).

Prompt additions:

```text
Bedtime targets:
- Weekday bedtime: 20:00
- Weekend bedtime: 20:30
- Desired wind-down: 30 minutes

Activities that helped in the past: bath, reading books
Activities to avoid: screen time after 19:00
```

### 2.3 ChoresAgent (Preview)

Even if the full Chores agent is Step 33, we design now so it can read:

- Household composition (how many kids, ages).
- Schedule (busy days) when distributing chores.
- Memories about which chores are feasible / completed successfully.

---

## 3. Writing Memories from Agent Runs

To make personalization compound over time, agents should **write back** small facts and preferences.

### 3.1 Memory Write Helper

**File:** `gateway/gateway/store/profile.py`

We already have:

```python
def upsert_memory(user_id: int, kind: str, key: Optional[str], value: Dict[str, Any], ttl_days: Optional[int] = None) -> int:
    ...
```

We’ll define some **conventions** for keys:

- Meals:
  - `meals/like/<slug>` (e.g., `meals/like/chicken-tacos`)
  - `meals/dislike/<slug>`
- Routines:
  - `routines/success/<date>`
  - `routines/activity_like/bedtime-reading`

### 3.2 Hooking into Agents

After a successful run:

- MealPlannerAgent:
  - If user saves the plan as an artifact (`artifact_type="meal_plan"`), we can:
    - Upsert memory with:
      - `kind="preference"`
      - `key="meals/plan/<artifact_id>"`
      - `value={"domain":"meals","plan_id":artifact_id,"kids_ages":[...],"allergies":[...]}`
- RoutineAgent:
  - Similar approach for saved routines.

Where to wire:

- **Option A (simpler for Step 31):**
  - Add a small helper in the artifact creation path (`routes/artifacts.py`) that, when saving:
    - Writes a memory summarizing the artifact (domain, ids, basic metadata).
- **Option B (later):**
  - Use an async worker to summarize user feedback (thumbs up/down) into new memories.

For Step 31 we stick to **Option A**: cheap, synchronous, and immediate.

---

## 4. Assist Endpoint – Passing Context into Agents

**File:** `gateway/gateway/routes/assist.py`

Ensure the assist stream calls `build_context` with a domain per mode:

- Mode `meals`:

```python
ctx = build_context(db, user_id=user_id, domains=["meals"])
result = await meal_agent.run(
    user_id=user_id,
    prompt=inp.goal,
    profile=ctx.get("profile", {}),
    context=ctx,
)
```

- Mode `routines`:

```python
ctx = build_context(db, user_id=user_id, domains=["routines"])
result = await routine_agent.run(
    user_id=user_id,
    prompt=inp.goal,
    profile=ctx.get("profile", {}),
    context=ctx,
)
```

The goal: **every** agent run sees the same `profile + memories` view, tailored by domain.

---

## 5. Evaluations: Personalized Behavior

We extend the eval harness to check personalization:

- **Meals cases**:

  - Goldset includes allergies and diet prefs; judge prompts penalize plans that:
    - Contain allergens or ignored cuisines entirely.
  - Example: child with egg allergy → any “omelette” or “egg salad” should be flagged.

- **Routine cases**:
  - Goldset encodes bedtime windows and age ranges:
    - E.g., 3‑year‑old with 20:00 bedtime should not get a routine ending at 22:00.

Implementation:

- Add config/docs for a **“personalization” eval suite** that:
  - Asserts constraints are respected.
  - Uses the existing LLM judge with extra instructions about personalization.

---

## 6. Definition of Done

- **Context Builder**

  - `build_context` produces a canonical `profile` structure (`household.kids[*].age_years`, `preferences.diet`, `schedule.bedtime`).
  - Domain‑filtered memories are supported via `domains` / `key_prefix`.

- **Agents**

  - MealPlannerAgent:
    - Reads canonical profile + memories.
    - Planning prompts include ages, allergies, cuisines, diet style, liked/disliked meals.
  - RoutineAgent:
    - Uses ages + bedtime windows + past activity memories in prompts.
  - (Preview) ChoresAgent:
    - Designed to consume the same context pattern, even if implemented in Step 33.

- **Memory Writes**

  - Saving a meal plan/routine artifact writes at least one structured preference/fact memory using the key conventions above.

- **Assist Endpoint**

  - Each mode (`meals`, `routines`) calls `build_context` with appropriate `domains` and passes `profile` + full `context` into the agent.

- **Evals**
  - At least 1–2 personalization eval cases for meals and routines, asserting:
    - Allergies and bedtime windows are respected.
    - Plans/routines acknowledge core profile data (ages, constraints).

Once Step 31 is complete, the assistant moves from “smart template” to genuinely **family‑aware**, setting the stage for Step 32’s unified orchestrator and Step 34’s daily briefing.

---

## Appendix: Claude Code Task Prompt

You can paste this whole block into a new Claude Code session to implement this step:

```text
You are Claude Code working on the Parenting Assistant backend.

## Goal

Implement **Step 31 – Assistant Personal Memory & Profile-Aware Planning** in this repo.

Make the assistant actually use what it knows about the family when planning meals and bedtime routines, by:

- Normalizing the profile + memory context.
- Passing that context into agents.
- Updating agents to read from it explicitly.
- Writing back lightweight memories when artifacts are saved.
- Adding basic personalization eval coverage.

## Repo context

Monorepo path (backend): `parenting-assistant-platform/gateway/gateway`

Relevant existing pieces:

- `context/builder.py` – builds `profile` + `memories` context for a user.
- `store/profile.py` – `get_or_create_profile`, `update_profile`, `upsert_memory`, `query_memories`.
- `routes/memory.py` – `/v1/memory/profile` & memory routes.
- `agents/meal_agent.py` – `MealPlannerAgent`.
- `agents/routine_agent.py` – bedtime routine agent.
- `routes/assist.py` – `/v1/assist/stream` entrypoint.
- `routes/artifacts.py` + `store/artifacts.py` – saving artifacts.

The step spec is in: `ChatGPTSteps/STEP_31_ASSISTANT_PERSONAL_MEMORY.md`.

## Tasks

Work through these in order, editing code directly:

1. **Normalize profile structure in `build_context`:**
   - In `context/builder.py`, after `get_or_create_profile(user_id)`:
     - Ensure `context["profile"]` exposes a **canonical structure**:
       - `household.kids[*].age_years` (and optional `bedtime`).
       - `preferences.diet` with keys: `allergies`, `avoid_ingredients`, `preferred_cuisines`, `diet_style`.
       - `schedule.bedtime` with `weekday`, `weekend`, `wind_down_minutes`.
     - Preserve any legacy fields but ensure these canonical keys always exist (empty defaults ok).
   - Keep the existing try/except behavior: failures loading profile/memories should not break requests.

2. **Domain-scoped memories in `build_context`:**
   - Use the existing `domains: list[str] | None` argument to filter memories:
     - For meals, we will pass `domains=["meals"]`.
     - For routines, `domains=["routines"]`.
   - Implement a simple convention using `key_prefix` when calling `query_memories`:
     - Keys starting with `"meals/"` for meal-related memories.
     - Keys starting with `"routines/"` for routine-related memories.
   - Populate `context["memories"]` with only those memories when `domains` is provided; keep existing behavior when `domains` is `None`.

3. **Update `MealPlannerAgent` to use profile + memories:**
   - In `agents/meal_agent.py` `run()`:
     - Stop ad-hoc `household` parsing and instead read from canonical `profile` fields:
       - `kids = profile.get("household", {}).get("kids", [])`
       - `ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]`
       - `diet = profile.get("preferences", {}).get("diet", {})`
       - Extract `allergies`, `avoid_ingredients`, `preferred_cuisines`, `diet_style`.
     - From `context.get("memories", [])`, derive:
       - `liked_meals` and `disliked_meals` where `value["domain"] == "meals"` and `value["sentiment"] in {"like","dislike"}`.
     - Incorporate all of the above into the **planning prompt** (`planning_user`) so the model:
       - Always respects allergies / avoid_ingredients.
       - Prefers `preferred_cuisines` and `diet_style`.
       - Leans towards `liked_meals` and away from `disliked_meals`.
   - Do not change the public interface of the agent or route.

4. **Update Routine agent similarly:**
   - In `agents/routine_agent.py`:
     - Read from canonical `profile`:
       - Kids’ ages: `household.kids[*].age_years`.
       - Bedtime prefs: `schedule.bedtime.weekday`, `schedule.bedtime.weekend`, `wind_down_minutes`.
     - From `context["memories"]`, derive:
       - Soothing activities that helped (`value["domain"] == "routines"`, `sentiment=="like"`).
       - Activities to avoid (`sentiment=="dislike"` or explicit “avoid” flag).
     - Weave those into planner prompts so routines:
       - Target the right end time (e.g., finishing by weekday bedtime).
       - Prefer successful soothing activities, avoid known triggers.

5. **Ensure `/v1/assist/stream` passes domain-specific context:**
   - In `routes/assist.py`, where you call agents:
     - For meal mode, call `build_context(db, user_id=user_id, domains=["meals"])`.
     - For routine mode, `domains=["routines"]`.
   - Pass both `profile=ctx.get("profile", {})` and the full `context=ctx` into agents.

6. **Write back simple memories when artifacts are saved:**
   - In `routes/artifacts.py` or `store/artifacts.py` (choose the least-invasive place):
     - When creating a `meal_plan` artifact, also call `upsert_memory` to store:
       - `kind="preference"`
       - `key=f"meals/plan/{artifact_id}"` (or similar)
       - `value` with at least: `{"domain":"meals","plan_id":artifact_id}` and any easy-to-grab metadata (e.g. `kids_ages`, `allergies`).
     - Do the same for `bedtime_routine` artifacts under a `routines/` key.
   - Keep this write best-effort—if the memory insert fails, the artifact creation should still succeed.

7. **Add / extend eval cases for personalization:**
   - In `eval/goldset/` and eval config:
     - Add at least 1–2 cases for meals where the profile includes an allergy; eval/judge should penalize outputs that include that allergen.
     - Add at least 1 routine case where bedtime and age are specified; judge should flag routines that end way past bedtime.
   - Reuse the existing evaluation harness; adjust judge instructions minimally to mention personalization.

8. **Run tests / lints and fix regressions:**
   - Run the existing test + eval commands used in earlier steps.
   - Fix any straightforward regressions introduced by the changes above.

## Constraints

- Do not break existing public APIs (`/v1/assist/stream`, `/v1/memory/profile`, `/v1/artifacts`).
- Follow existing code style and patterns (e.g., how assist routes instantiate and call agents).
- Keep memory writes and context building **defensive**: failures in profile/memory loading must not crash requests.

## Definition of Done

- `build_context` returns a canonical, documented profile structure and domain-scoped memories.
- Meal planner and routine agents read and **use** this context in their prompts (ages, allergies, cuisines, bedtime windows, liked/disliked items).
- Saving meal plan and bedtime routine artifacts writes at least one structured memory per artifact.
- `/v1/assist/stream` passes the right `domains` into `build_context` for meals and routines.
- Personalization evals exist and pass for the new behavior.
```
