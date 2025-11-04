# Step 2 — Context Layer + Routes + pgvector + Model Router ✅

Step 2 adds the context building layer, user/household routes, pgvector support, and model router stubs.

## What Was Added

### 1. New Routes

#### User Routes (`gateway/routes/users.py`)
- `POST /v1/users/upsert` - Create or retrieve user by Apple sub

#### Household Routes (`gateway/routes/households.py`)
- `POST /v1/households/upsert` - Create or update household preferences
- `GET /v1/households/by_user/{user_id}` - Get household by user ID

### 2. Context Builder

**`gateway/context/builder.py`**
- `build_context()` - Merges user profile (household prefs) into context
- Returns structured context with user_id, profile, and domains

### 3. Model Router (Stub)

**`gateway/model_router/`**
- `router.py` - ModelRouter class with stub implementation
- `GenerateParams` - Pydantic model for LLM parameters
- `ProviderName` - Type literal for provider selection

Returns canned responses in Step 2. Will be wired to real providers in Step 3.

### 4. Database Updates

**pgvector Extension:**
- Enabled via migration: `CREATE EXTENSION IF NOT EXISTS vector`
- New `vectors` table for embeddings (1536 dimensions for OpenAI)
- Indexed on `kind` and `doc_id` for efficient lookups

**Vector Model:**
- Added `Vector` ORM model in `models.py`
- Fields: `id`, `kind`, `doc_id`, `embedding`, `meta`

### 5. Updated Assist Endpoint

**`gateway/routes/assist.py`**
- Now accepts `AssistIn` with `user_id`, `goal`, `mode`, `budget_cents`
- Builds context using `build_context()`
- Streams events: `context` → `token` → `final` → `done`
- Integrates with ModelRouter (stub)

### 6. Scripts

**`scripts/seed_context.py`**
- Seeds demo user with Apple sub: `demo-apple-sub`
- Creates household with:
  - 2 adults
  - Kids ages: 4, 1
  - Allergies: nuts
  - Cuisines: mediterranean, italian

## Testing

### 1. Health Check
```bash
curl -s localhost:8000/v1/health
```
Expected: `{"status":"healthy","database":"healthy"}`

### 2. User Upsert
```bash
curl -s -X POST localhost:8000/v1/users/upsert \
  -H 'content-type: application/json' \
  -d '{"apple_sub":"demo-apple-sub"}'
```
Expected: `{"id":1,"apple_sub":"demo-apple-sub"}`

### 3. Get Household
```bash
curl -s localhost:8000/v1/households/by_user/1
```
Expected: Full household object with prefs

### 4. Streaming Assist
```bash
curl -N -X POST localhost:8000/v1/assist/stream \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"goal":"plan next week meals","mode":"meals"}'
```

Expected events:
- `context` - User profile and preferences
- `token` - Planning tokens
- `final` - Stub model response
- `done` - Timing information

## Setup Commands

```bash
# Build and start
make up

# Run migrations (includes pgvector)
make migrate

# Seed context data
make seed_context

# Test endpoints
curl -s localhost:8000/v1/health
```

## Architecture

```
┌─────────────────────────────────────────────┐
│  FastAPI Gateway (v0.2.0)                   │
├─────────────────────────────────────────────┤
│  Routes:                                    │
│  • /v1/health                               │
│  • /v1/users/upsert                         │
│  • /v1/households/*                         │
│  • /v1/assist/stream                        │
└─────────────────┬───────────────────────────┘
                  │
      ┌───────────┴───────────┐
      │                       │
┌─────▼──────┐      ┌────────▼─────────┐
│  Context   │      │  Model Router    │
│  Builder   │      │  (Stub)          │
└─────┬──────┘      └──────────────────┘
      │
┌─────▼──────────────────────────────────┐
│  PostgreSQL + pgvector                 │
│  • users                               │
│  • households (prefs JSON)             │
│  • agent_runs                          │
│  • vectors (embeddings)                │
└────────────────────────────────────────┘
```

## Next Steps (Step 3)

- Wire real LLM providers (OpenAI, Anthropic, Together)
- Implement RAG indexer for recipes
- Create typed tools:
  - `fetch_recipes` (with seed corpus)
  - `consolidate_groceries`
  - `schedule_chores`
  - `suggest_routine`
- Add JSON schema validation for tool I/O
- Implement retry logic and budget tracking

---

**Status:** ✅ Complete and tested
