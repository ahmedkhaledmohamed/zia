# Parenting Assistant Platform

## 🎉 Zia is Live on the App Store!

The iOS app **Zia** is now officially available on the Apple App Store! This backend powers the full-stack AI platform that helps families with meal planning, chore scheduling, and daily routines.

---

An AI-powered parenting assistant that helps families with meal planning, chore scheduling, and daily routines. Built with FastAPI, PostgreSQL (pgvector), and multi-provider LLM support (Anthropic Claude, OpenAI GPT).

## Features

### 🍽️ Meal Planning (Step 29: Grocery Lists + Variance Improvements)
- **Automatic Grocery Lists** (Step 29):
  - Extracts ingredients from recipe metadata in RAG documents
  - Smart categorization by aisle (produce, meat, dairy, pantry, bakery)
  - Generated alongside meal plans for easy shopping
  - Saved with meal plan artifacts for future reference
  - Ingredient metadata stored in recipe JSONB for flexibility
- **Advanced Variance Control**: Semantic similarity checking with embedding-based deduplication (cosine similarity threshold: 0.75)
- **Intelligent Cuisine Rotation**: Detects recently used cuisines and suggests alternatives for variety
- **Multi-Attempt Generation**: Up to 3 attempts with escalating variety prompts if plans are too similar
- **Enhanced LLM Sampling**:
  - Temperature increased to 0.7 for more creative outputs
  - `frequency_penalty=0.5` to reduce token repetition
  - `presence_penalty=0.3` to encourage topic diversity
- **Recipe Randomization**: Fetches 12 recipes, randomly samples 6 for variety in each generation
- **Expanded Recipe Database**: 70+ diverse recipes across 8+ cuisines (Italian, Mexican, Asian, Mediterranean, American, Middle Eastern, vegetarian, seafood)
- **Comprehensive Safety Content**: 512-line feeding safety guide with choking hazard information and age-appropriate guidelines
- **RAG-Powered Retrieval**: Semantic search with dietary restriction filtering
- **Kid-Friendly Focus**: Family-friendly meal suggestions based on household profile

### 📚 Knowledge Base & RAG (Step 16 + 26B Updates)
- **24 document chunks** across 6 parenting domains using pgvector (expanded from 15)
- **OpenAI text-embedding-3-large** embeddings (3072 dimensions)
- **Safety**: Feeding safety, choking hazards, age-appropriate foods
- **Development**: Developmental milestones across age groups
- **Discipline**: Positive discipline strategies and techniques
- **Routines**: Bedtime routines for toddlers with sleep tips
- **Tips**: Picky eating solutions and nutritional guidance
- **Meals** (Step 26B - Massively Expanded):
  - **9 chunks** of meal planning content (up from 0)
  - **546-line meal_planning.md**: 70+ recipes across 8+ cuisines with meal prep strategies
  - **512-line feeding_safety.md**: Comprehensive choking hazard guide with emergency procedures
  - Italian, Mexican, Asian, Mediterranean, American, Middle Eastern, vegetarian, seafood recipes
  - Quick dinners, slow cooker meals, sheet pan dinners, breakfast for dinner options
  - Age-appropriate feeding guidelines (6 months - 4+ years)
  - Food allergy introduction protocols and emergency response
- Idempotent ingestion pipeline with word-based chunking (900 words, 150 overlap)
- Semantic search with L2 distance and optional domain filtering
- Backward compatible with existing recipe search functions
- **Production Verified**: ✅ Ingested and tested on DigitalOcean App Platform (Nov 2025)

### 🧹 Chore Scheduling
- Recurring chore scheduling with weekday patterns
- 2-week planning with customizable time slots
- Family-friendly task summaries

### 🌙 Daily Routines
- Age-appropriate routine generation (bedtime, morning, etc.)
- LLM-powered step-by-step guidance
- Calm, screen-free activity suggestions

### 🛡️ Safety & Policy Layer
- YAML-based content filtering and age gates
- PII redaction (phone numbers, emails, addresses)
- Medical content refusal with safe fallback messages
- Domain-specific policy enforcement

### 📊 Observability & Analytics
- OpenTelemetry distributed tracing
- Feedback API for user signals (up/down/edit)
- Run metrics tracking (latency, cost, model metadata)
- RAGAS evaluation harness for RAG quality
- **Token usage tracking**: Per-request input/output/total token counts
- **Cost analytics**: Real-time cost calculation based on actual usage
- **Daily cost tracking**: Automatic tracking in Redis with Prometheus metrics
- **Usage quotas**: Configurable monthly limits per user (default: 10 requests/month)
- **Admin dashboard**: Web-based UI for monitoring platform usage and costs
- **Admin endpoints**: Secure ops endpoints for experiments, health checks, and cost reporting

### 👤 Personalization & Memory (Step 17)
- **User Profiles**: Persistent storage for household composition, dietary preferences, and schedules
- **Long-term Memory**: Store user preferences, facts, and interaction summaries with TTL support
- **Consent Management**: User-controlled AI personalization and analytics consent gates
- **JSONB Storage**: Flexible schema for household (children, adults), pantry, schedule, and preferences
- **Memory Types**: fact, preference, interaction, summary with optional key-based organization
- **Auto-expiration**: Configurable TTL for memories (default: 90 days)
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🤖 Multi-Agent Orchestrator (Step 18 + 26B Enhancements + Step 44 Streaming)
- **Intent-Based Routing**: Automatically routes user requests to specialized agents
- **Token Streaming (Step 44)**: All agents now support real-time token streaming via `run_streaming()` method
  - AsyncGenerator pattern yielding (token, final_result) tuples
  - Planning and RAG phases run synchronously, synthesis phase streams
  - Orchestrator routes streaming requests to appropriate agent
  - /v1/assist/stream emits `token` events for real-time UI updates
- **Four Specialized Agents**:
  - **MealPlannerAgent** (Step 29 Enhanced):
    - **Automatic grocery list generation** from recipe ingredient metadata
    - RAG-powered recipe search with semantic similarity deduplication
    - Intelligent cuisine rotation based on saved meal history
    - Multi-attempt generation with escalating variety prompts
    - Recipe randomization (fetch 12, sample 6) for diversity
    - Enhanced LLM sampling (temp=0.7, frequency_penalty=0.5, presence_penalty=0.3)
    - Cosine similarity checking against recent artifacts (threshold: 0.75)
    - Grocery consolidation by aisle (produce, meat, dairy, pantry, bakery)
  - **RoutineAgent**: Age-appropriate daily routine generation (bedtime, morning, etc.)
  - **ChoresAgent**: Household chore scheduling and task planning with family-friendly guidance
  - **GenericParentingAgent**: General parenting advice using knowledge base retrieval
- **Two-Phase LLM Strategy**:
  - Planning phase: Low temperature (0.1) for structured outputs
  - Synthesis phase: Moderate to high temperature (0.3-0.7) for natural language generation
- **Unified Response Format**: All agents return consistent `{"text": str, "usage": {...}, "cost_usd": float, "meta": {...}}` structure
- **Profile Integration**: Agents automatically fetch and use user profiles for personalization
- **RAG Integration**: Domain-filtered semantic search for each agent type
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 💰 Cost & Latency Controls (Step 19)
- **Intelligent Model Routing**: Automatic selection between cheap and expensive models based on prompt complexity
- **Cross-User Redis Caching**: TTL-based caching (5 minutes) shared across users for cost savings
  - **Smart User Tracking**: Same user gets fresh results, different users benefit from cache
  - **Cache Behavior**: Cache key based on prompt only (not user profile)
  - **User Variety**: Each user gets fresh, varied responses on repeated requests
  - **Cost Optimization**: Platform saves costs when different users make similar requests
- **Configurable Thresholds**: Separate routing thresholds for planning (220 chars) and synthesis (160 chars)
- **Enhanced Observability**: All responses include routing metadata (`routed_model`, `cache_hit`)
- **Performance Impact**:
  - **Cache HIT latency**: ~20ms (vs 10-15 seconds for LLM calls)
  - **Cross-user cost savings**: Platform-level optimization when users make similar requests
  - **Latency improvement**: 99%+ reduction on cache hits
- **Graceful Degradation**: System works without Redis (caching disabled, routing still functions)
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🎨 Design System Integration (Steps 20-23)

**[View Design System in Figma](https://www.figma.com/design/Fs048teXAsKZxzsaTBEPPP/Parenting-Assistant-%E2%80%93-Design-System?node-id=144-58&t=ifSrUn4XO1m5n6Gs-1)**

- **Figma → Design Tokens Export**: Automated extraction of design tokens from Figma via REST API
- **Swift Code Generation**: Auto-generate `DesignSystem.swift` from tokens.json with SwiftUI-compatible code
- **Figma Plugin**: Development plugin for programmatic UI screen generation
- **Design Token Categories**:
  - Colors: bgPrimary, bgSurface, accent, textPrimary, textSecondary (9 tokens)
  - Spacing: xs, sm, md, lg, xl, xxl (6 values)
  - Radius: sm, md, lg, pill (4 corner radius values)
  - Typography: title, subtitle, body, caption (4 text styles)
- **Generated UI Screens**: Home, AI Chat, Meal Planner, Bedtime Routine (iPhone 15 size: 390x844)
- **Design System Page (Step 23B)**: Extended Figma plugin to generate dedicated component library page
  - **Buttons frame**: Primary, secondary, ghost variants with consistent styling
  - **Cards frame**: Meal card and routine card examples with metadata
  - **Chat frame**: User bubble (accent color) and assistant bubble (white with border)
  - Components match iOS SwiftUI implementation from Step 23A
  - Page name: "Parenting Assistant – Design System"
- **Workflow Pipeline**: Figma design → tokens.json → DesignSystem.swift → SwiftUI implementation
- **Makefile Commands**: `make figma.tokens`, `make designsystem.swift`, `make designsystem.all`
- **Figma Plugin Usage**:
  - Open Figma Desktop → Plugins → Development → Import plugin from manifest...
  - Navigate to `design/figma-plugin-parenting/manifest.json`
  - Run plugin to generate both "Parenting Assistant UI (Generated)" and "Parenting Assistant – Design System" pages

### 📱 iOS App Integration (Step 24)
- **AssistClient Wrapper**: High-level Swift client for type-safe agent calls
  - `streamChat()`: Generic parenting agent with real-time SSE streaming
  - `generateMealPlan()`: Meal planning agent with grocery list generation
  - `generateBedtimeRoutine()`: Routine agent with structured step output
- **Three Screen Integrations**:
  - **ChatView**: Real-time chat with generic parenting agent (mode: nil)
  - **MealPlannerView**: Dynamic meal plan generation (mode: "meals")
  - **BedtimeRoutineView**: Bedtime routine creation (mode: "routines")
- **Swift Model Mapping**: AssistModels.swift mirrors backend Pydantic models
- **Thread-Safe Updates**: All UI updates wrapped in `Task { @MainActor in }`
- **Error Handling**: Callback-based error handling with user-friendly messages
- **Loading States**: Progress indicators and status messages during streaming

### 💾 AI Artifacts - Save & History (Step 25)
- **Persistent Storage**: Save AI-generated meal plans and bedtime routines for later reference
- **Backend Endpoints**:
  - `POST /v1/artifacts` - Create new artifact with type, title, and JSONB payload
  - `GET /v1/artifacts?artifact_type={type}&limit={n}` - List artifacts with filtering
  - `GET /v1/artifacts/{id}` - Retrieve specific artifact by ID
- **Database Schema**: `ai_artifacts` table with user_id FK, artifact_type enum, and JSONB payload
- **iOS Features**:
  - **Save Buttons**: One-tap save from MealPlannerView and BedtimeRoutineView
  - **SavedArtifactsView**: List view with filtering (All / Meal Plans / Routines)
  - **Detail View**: Full artifact display with grocery lists and routine steps
  - **Navigation**: Folder icon in toolbar for quick access to saved items
- **Data Structure**: Flexible JSONB storage for plan_text, structured data (meals, grocery, steps)
- **User Scoping**: Artifacts are user-private via foreign key constraint
- **Production Verified**: ✅ Fully working end-to-end with iOS app (Nov 2025)

### 👥 Household Profile Management (Step 30)
- **Default Adults**: New profiles automatically include 1 default adult ("Me", role: "parent")
- **Structured Schema**:
  - `adults`: Array of objects with `name` and `role` fields
  - `kids`: Array of objects with `name`, `age_years`, and optional `bedtime` fields
- **Database Migration**: Alembic migration updates `touch_user_profile()` function to create default household
- **Data Backfill**: Comprehensive SQL scripts to migrate existing profiles from old schema
- **iOS Integration**:
  - **HouseholdProfileView**: Manage adults and children in household
  - **Client-Side IDs**: UUID generation for SwiftUI Identifiable conformance
  - **Type-Safe Models**: Codable structs with custom CodingKeys for backend compatibility
- **Schema Evolution**: Migrated from `{adults: number, children: [...]}` to `{adults: [...], kids: [...]}`
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🧠 Assistant Personal Memory & Profile-Aware Planning (Step 31)
- **Profile Normalization**: Canonical structure with guaranteed keys for reliable agent access
  - `household.kids[*].age_years` - Normalized from legacy `age` field
  - `preferences.diet.{allergies, avoid_ingredients, preferred_cuisines, diet_style}`
  - `schedule.bedtime.{weekday, weekend, wind_down_minutes}`
- **Domain-Scoped Memories**: Filtered memory retrieval by key prefix (`meals/`, `routines/`)
  - Improves relevance and reduces noise in agent context
  - Memories automatically scoped to agent domain
- **Personalized Meal Planning**:
  - **CRITICAL: Allergy Safety** - Never suggests allergens for users with allergies
  - Respects dietary restrictions and preferences
  - Prefers liked meals and avoids disliked meals from memory
  - Favors preferred cuisines and diet styles
  - Age-appropriate portions for children
- **Personalized Bedtime Routines**:
  - Routines finish by target bedtime (weekday/weekend aware)
  - Includes specified wind-down time
  - Incorporates soothing activities from memory
  - Avoids trigger activities from memory
  - Age-appropriate for household children
- **Memory Writeback**: Automatic memory creation when artifacts are saved
  - Meal plans → `meals/plan/{id}` with allergies and kids ages
  - Routines → `routines/plan/{id}` with metadata
  - 90-day TTL for automatic cleanup
- **Enhanced Evaluation**: LLM judge penalizes allergen violations (score 0.0)
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🔄 Automatic Token Refresh
- **JWT Token Refresh Endpoint**: `/v1/auth/refresh-v2` for seamless re-authentication
  - Accepts expired tokens and issues fresh 24-hour tokens
  - Validates token signature and user existence
  - Prevents "session expired" interruptions
- **iOS Auto-Refresh**: Background service checks token every 15 minutes
  - Proactively refreshes 60 minutes before expiry
  - Graceful error handling with automatic sign-out on failure
  - Manual refresh option in debug builds
- **Security**: Token signature validation prevents forgery, user must exist in database
- **Production Verified**: ✅ Deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🔐 Apple Sign In Integration
- **JWT Authentication**: RS256 tokens with RSA key pairs
- **Audience Validation**: Matches iOS bundle ID (`com.ParentingAssistant.ParentingAssistantiOS`)
- **Issuer Verification**: Validates tokens from `https://appleid.apple.com`
- **Secure Token Storage**: iOS Keychain integration for JWT and user ID persistence
- **Session Management**: Automatic re-authentication on app launch
- **User Privacy**: Sign in with Apple provides privacy-first authentication with email hiding options
- **Production Verified**: ✅ Fully deployed and tested on DigitalOcean App Platform (Nov 2025)

### 🚀 Guided Onboarding & Beta Cohort Instrumentation (Step 40)
- **Onboarding Defaults**: New profiles automatically get `onboarding_completed: false` and `onboarding_version: 0`
- **Prometheus Metrics**: Three counters for activation funnel tracking:
  - `onboarding_started_total{beta_cohort}` - Flows started
  - `onboarding_completed_total{beta_cohort}` - Flows completed
  - `first_plan_generated_total{intent, beta_cohort}` - First AI plans generated
- **Completion Detection**: Profile PATCH endpoint increments `onboarding_completed_total` when flag changes from false to true
- **First Plan Tracking**: Assist endpoint tracks first run per user with intent label (meals/routines)
- **Beta Cohort Tagging**: Optional `beta_cohort` field in preferences for A/B testing
- **Production Ready**: Metrics exportable to Grafana for funnel analysis

### 🏃 Run Mode - Routine Run Tracking (Step 42)
- **RoutineRun Model**: Database schema for tracking interactive routine executions
  - Links to saved routine artifacts via `artifact_id`
  - Status tracking: `in_progress`, `completed`, `abandoned`
  - Step completion counts for progress calculation
- **API Endpoints**:
  - `POST /v1/routine-runs/start` - Start new routine run
  - `POST /v1/routine-runs/{id}/step` - Complete a step
  - `POST /v1/routine-runs/{id}/complete` - Finish routine
  - `POST /v1/routine-runs/{id}/abandon` - Cancel routine
  - `GET /v1/routine-runs/active` - Get current active run
  - `GET /v1/routine-runs/stats` - Get streak and completion stats
- **Streak Calculation**: Timezone-aware consecutive day tracking
- **Stats Aggregation**: Completion rate, total runs, longest streak
- **Production Ready**: ✅ Deployed and tested on DigitalOcean App Platform

### 🛒 Grocery Checklist - Shopping Sessions (Step 43)
- **GrocerySession Model**: Database schema for interactive shopping sessions
  - Items stored as JSONB array with name, aisle, quantity, unit, checked, skipped
  - Links to meal plan artifacts via `artifact_id`
  - Auto-add to pantry flag for completion sync
- **API Endpoints**:
  - `POST /v1/grocery-sessions/start` - Start shopping session
  - `POST /v1/grocery-sessions/{id}/check` - Check/uncheck item
  - `POST /v1/grocery-sessions/{id}/skip` - Skip unavailable item
  - `POST /v1/grocery-sessions/{id}/complete` - Finish and sync to pantry
  - `POST /v1/grocery-sessions/{id}/abandon` - Cancel session
  - `GET /v1/grocery-sessions/active` - Get active session
  - `GET /v1/grocery-sessions/stats/summary` - Shopping statistics
- **Pantry Integration**: Checked items auto-added to user's pantry on completion
- **Session Handling**: Only one active session per user, returns existing session info on conflict
- **Production Ready**: ✅ Deployed and tested on DigitalOcean App Platform

### 🔔 Push Notifications (iOS)
- **APNs Integration**: Backend supports Apple Push Notification service
- **Push Token Management**: Store and manage device tokens per user
- **Notification Preferences**: User-configurable notification types
- **Secure Token Storage**: Push tokens stored with user association

### 💬 Multi-Turn Conversation Memory
- **Conversation Persistence**: Save and resume conversations across sessions
- **Message History**: Store assistant and user messages with timestamps
- **Conversation Context**: Maintain context window for follow-up questions
- **Auto-Expiry**: Conversations expire after inactivity (configurable TTL)
- **API Endpoints**:
  - `GET /v1/conversations/active` - Get or create active conversation
  - `GET /v1/conversations/{id}/messages` - Get conversation history
  - Conversation ID passed to assist endpoints for context

### 📄 App Store Compliance Pages
- **Support Page**: `/support` - User support information and contact
- **Privacy Policy**: `/privacy` - Privacy policy for App Store submission
- **HTML Responses**: Clean, styled pages served directly from FastAPI

### 🗑️ Account Deletion (App Store Guideline 5.1.1)
- **Full Data Deletion**: Permanently delete all user data on request
- **Cascading Deletes**: Removes all related data in correct order:
  - User memories, AI artifacts, conversations
  - Routine runs, grocery sessions, agent runs
  - Feedback, user profiles, households, push tokens
  - Finally the user account itself
- **API Endpoints**:
  - `DELETE /v1/account/delete` - Permanently delete account
  - `GET /v1/account/data-summary` - Preview data to be deleted

### 🛡️ Secrets Management & Deployment Safety
- **Automated Backup System**: `.do/backup-secrets.sh` script for encrypted secret backups
- **AES-256 Encryption**: GPG-encrypted backups with passphrase protection
- **Backup Rotation**: Automatically keeps last 10 backups
- **Recovery Documentation**: Comprehensive `.do/README-SECRETS.md` with step-by-step recovery procedures
- **Safety Rules**: Never use `doctl apps update --spec` - always use DigitalOcean web UI for secret updates
- **Version Control**: Encrypted backups committed to repository for disaster recovery
- **Production Verified**: ✅ Backup system tested and documented (Nov 2025)

### 🔄 Multi-Provider LLM Support
- **Proprietary Models**: Anthropic Claude, OpenAI GPT-4o-mini
- **Open-Source Models**: Together AI, HuggingFace API, self-hosted TGI/vLLM
- Unified routing with `oss/` prefix for open-source models
- Automatic fallback chains for resilience
- Budget enforcement with token estimation
- Cost optimization: Use OSS models for development/testing

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        iOS Client                           │
│                  (Swift, SwiftUI - Step 6)                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Gateway                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ /v1/assist   │  │ /v1/memory   │  │ /v1/admin    │     │
│  │  /stream     │  │ /profile     │  │ /dashboard   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │       Multi-Agent Orchestrator (Step 18)             │  │
│  │                                                        │  │
│  │   ┌─────────────┐    ┌────────────────────┐         │  │
│  │   │   Intent    │───▶│  MealPlannerAgent  │         │  │
│  │   │ Classifier  │    │  (RAG + Planning)  │         │  │
│  │   └─────────────┘    └────────────────────┘         │  │
│  │         │                                             │  │
│  │         ├───────────▶ ┌────────────────────┐         │  │
│  │         │             │   RoutineAgent     │         │  │
│  │         │             │  (2-Phase LLM)     │         │  │
│  │         │             └────────────────────┘         │  │
│  │         │                                             │  │
│  │         └───────────▶ ┌────────────────────┐         │  │
│  │                       │ GenericParentAgent │         │  │
│  │                       │  (Knowledge RAG)   │         │  │
│  │                       └────────────────────┘         │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Safety       │  │ Model Router │  │ RAG Engine   │     │
│  │ Engine       │  │ (Multi-LLM)  │  │ (pgvector)   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Data & Infrastructure                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ PostgreSQL   │  │ Redis        │  │ OpenTelemetry│     │
│  │ (pgvector)   │  │ (costs/cache)│  │ (OTLP)       │     │
│  │              │  │              │  │              │     │
│  │ • profiles   │  │ • daily cost │  │ • tracing    │     │
│  │ • memories   │  │ • quotas     │  │ • metrics    │     │
│  │ • knowledge  │  │              │  │              │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API key (required for embeddings, optional for LLM)
- Anthropic API key (optional)
- Together AI or HuggingFace API key (optional, for OSS models)
- Python 3.11+ (for local development)

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/ParentingAssistant/parenting-assistant-platform.git
   cd parenting-assistant-platform
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Start services**
   ```bash
   make up
   ```

4. **Run migrations**
   ```bash
   make migrate
   ```

5. **Seed database & ingest knowledge**
   ```bash
   make seed
   docker compose exec api python -m gateway.rag.ingest
   # This ingests 6 markdown files → 15 chunks across parenting domains
   ```

6. **Verify health**
   ```bash
   curl http://localhost:8000/v1/health
   ```

### Testing

```bash
# Smoke tests for all modes
make smoke_meals
make smoke_chores
make smoke_routines

# Run evals (RAGAS)
make evals

# Run pytest suite
make tests
```

## API Endpoints

### Assist Streaming
```bash
POST /v1/assist/stream
Content-Type: application/json
Authorization: Bearer <JWT>

{
  "goal": "Plan dinners next week kid-friendly, avoid nuts",
  "mode": "meals",
  "budget_cents": 10
}
```
**Note**: `user_id` is obtained from JWT authentication, not from request body.

**Response**: Server-Sent Events (SSE) stream
```json
{"event":"context","data":{...}}
{"event":"token","data":"Planning meals..."}
{"event":"tool_call","data":{"name":"fetch_recipes",...}}
{"event":"tool_result","data":{...}}
{"event":"final","data":{"plan_text":"...","grocery":{...}}}
{"event":"done","elapsed_ms":6900}
```

### Feedback
```bash
POST /v1/feedback
Content-Type: application/json

{
  "user_id": 1,
  "run_id": 0,
  "signal": "up",
  "comment": "Great meal plan!",
  "payload": {"helpful": true}
}
```

### Health Check
```bash
GET /v1/health
```

### RAG Knowledge Search
```bash
# Search recipes
GET /v1/rag/search/recipes?q=healthy%20dinner&k=3

# Search parenting knowledge
GET /v1/rag/search/knowledge?q=bedtime%20routine&k=3

# Search knowledge by type (safety, discipline, routines, development, tips)
GET /v1/rag/search/knowledge?q=choking%20hazards&kind=safety&k=2

# Search all content
GET /v1/rag/search/all?q=positive%20parenting&k=5
```

**Response**:
```json
{
  "query": "bedtime routine",
  "results": [
    {
      "meta": {
        "doc_id": "bedtime-routine",
        "chunk_index": 1,
        "title": "Bedtime Routines by Age",
        "kind": "routines",
        "file": "routines/bedtime-routine.md",
        "text": "**Duration**: 30-45 minutes..."
      },
      "distance": 0.83,
      "kind": null
    }
  ],
  "count": 1
}
```

### Usage Analytics

```bash
# Get user usage stats
GET /v1/users/{user_id}/usage?days=30
```

**Response**:
```json
{
  "user_id": 1,
  "period_days": 30,
  "total_runs": 5,
  "total_tokens": 1780,
  "input_tokens": 625,
  "output_tokens": 1155,
  "total_cost_cents": 5,
  "total_cost_usd": 0.05,
  "avg_tokens_per_run": 356.0,
  "models_used": {
    "openai/gpt-4o-mini": 10
  }
}
```

```bash
# Get platform-wide admin stats
GET /v1/admin/stats?days=30
```

**Response**:
```json
{
  "period_days": 30,
  "total_users": 15,
  "total_runs": 247,
  "total_tokens": 89234,
  "total_cost_cents": 247,
  "total_cost_usd": 2.47,
  "top_users": [
    {
      "user_id": 1,
      "total_tokens": 15620,
      "total_cost_cents": 42,
      "total_cost_usd": 0.42
    }
  ],
  "models_breakdown": {
    "openai/gpt-4o-mini": 380,
    "anthropic/claude-3-5-sonnet-latest": 114
  }
}
```

### Admin Dashboard

```bash
# Web-based admin dashboard
GET /v1/usage/admin/dashboard
```

Access the admin dashboard at `http://localhost:8000/v1/usage/admin/dashboard` to view:
- Real-time platform metrics (users, requests, tokens, costs)
- Top users by token usage
- Model usage breakdown
- Period selector (7/30/90 days)
- Auto-refresh functionality

### Admin Ops Endpoints (Allowlist Protected)

Secure admin-only endpoints for operational monitoring:

```bash
# View experiment configuration and sampling rates
GET /v1/admin/experiments
Authorization: Bearer <JWT>
```

**Response**:
```json
{
  "experiments": {
    "sonnet4_test": {
      "name": "sonnet4_test",
      "variants": [...],
      "traffic_pct": 10.0
    }
  },
  "online_eval_sample_pct": 0.05,
  "variant_counts": {}
}
```

```bash
# Comprehensive health checks (DB, Redis, providers)
GET /v1/admin/healthz
Authorization: Bearer <JWT>
```

**Response**:
```json
{
  "status": "ok",
  "checks": {
    "db": true,
    "redis": true,
    "providers": {
      "openai": true,
      "anthropic": true,
      "together": false
    },
    "response_time_ms": 42.3
  }
}
```

```bash
# Daily cost aggregation from Redis
GET /v1/admin/costs?days=14
Authorization: Bearer <JWT>
```

**Response**:
```json
{
  "days": 14,
  "total_usd": 12.3456,
  "daily": [
    {"date": "2025-11-08", "usd": 0.8234},
    {"date": "2025-11-07", "usd": 0.9012}
  ]
}
```

**Security**: All `/v1/admin/*` endpoints require:
1. Valid JWT authentication
2. User ID must be in `ADMIN_ALLOWLIST_USER_IDS` environment variable

### Memory & Personalization API (Step 17)

Manage user profiles and long-term memories with consent-gated access:

```bash
# Get or create user profile
GET /v1/memory/profile
Authorization: Bearer <JWT>
```

**Response**:
```json
{
  "user_id": 1,
  "consent_ai": true,
  "consent_analytics": true,
  "household": {
    "children": [
      {"name": "Alice", "age": 5, "dietary_restrictions": ["peanuts"]},
      {"name": "Bob", "age": 2, "dietary_restrictions": []}
    ],
    "adults": 2
  },
  "pantry": {
    "staples": ["rice", "pasta", "olive oil"],
    "fresh": ["eggs", "milk", "chicken"]
  },
  "schedule": {
    "dinner_time": "18:00",
    "bedtime": "20:00"
  },
  "preferences": {
    "cuisine": ["italian", "mexican"],
    "cooking_time": "30min",
    "complexity": "easy"
  }
}
```

```bash
# Update user profile (partial)
PATCH /v1/memory/profile
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "household": {
    "children": [{"name": "Alice", "age": 5, "dietary_restrictions": ["peanuts"]}],
    "adults": 2
  },
  "preferences": {
    "cuisine": ["italian"]
  }
}
```

```bash
# Create or update a memory
POST /v1/memory/upsert
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "kind": "preference",
  "key": "favorite_meal",
  "value": {
    "meal": "spaghetti carbonara",
    "reason": "Alice loves it and easy to make"
  },
  "ttl_days": 90
}
```

**Response**:
```json
{
  "ok": true,
  "id": 1
}
```

```bash
# Query user memories
POST /v1/memory/query
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "kinds": ["preference", "fact"],
  "key_prefix": "favorite_",
  "limit": 10
}
```

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "kind": "preference",
      "key": "favorite_meal",
      "value": {
        "meal": "spaghetti carbonara",
        "reason": "Alice loves it and easy to make"
      },
      "created_at": "2025-11-14T01:07:51.310051+00:00",
      "expires_at": "2026-02-12T01:07:51.283510+00:00"
    }
  ]
}
```

```bash
# Delete a memory
DELETE /v1/memory/delete/{mem_id}
Authorization: Bearer <JWT>
```

**Memory Types**:
- `fact`: Factual information about the user/household
- `preference`: User preferences and likes/dislikes
- `interaction`: Notable past interactions or conversations
- `summary`: Synthesized summaries of user behavior

**Consent Gates**: All memory writes require `consent_ai: true` in user profile.

## Development

### Makefile Commands

| Command | Description |
|---------|-------------|
| `make up` | Build and start all containers |
| `make down` | Stop and remove all containers |
| `make logs` | Tail API logs |
| `make migrate` | Run database migrations |
| `make seed` | Seed users and households |
| `make rag.ingest` | Ingest knowledge base (6 files → 15 chunks) |
| `make rag.ingest SRC=path/to/docs` | Ingest from custom directory |
| `make smoke_meals` | Test meals mode |
| `make smoke_chores` | Test chores mode |
| `make smoke_routines` | Test routines mode |
| `make evals` | Run RAGAS evaluations |
| `make tests` | Run pytest suite |
| `make usage.user USER_ID=1 DAYS=30` | Query user usage stats |
| `make usage.admin DAYS=30` | Query admin platform stats |
| `make usage.db` | Direct database query for usage |
| `make eval.run` | Run evaluation harness |
| `make figma.tokens` | Export design tokens from Figma (requires env vars) |
| `make designsystem.swift` | Generate DesignSystem.swift from tokens.json |
| `make designsystem.all` | Complete Figma → Swift pipeline |

### Project Structure

```
parenting-assistant-platform/
├── gateway/                    # FastAPI application
│   ├── gateway/
│   │   ├── routes/            # API endpoints (assist, feedback, rag, memory, admin)
│   │   ├── agents/            # Multi-agent orchestrator (Step 18)
│   │   │   ├── orchestrator.py    # Main orchestrator with intent routing
│   │   │   ├── intent.py          # Intent classification
│   │   │   ├── meal_agent.py      # Meal planning agent
│   │   │   ├── routine_agent.py   # Daily routine agent
│   │   │   ├── generic_agent.py   # General parenting agent
│   │   │   ├── llm_runtime.py     # Unified LLM interface
│   │   │   └── base.py            # Base agent class
│   │   ├── model_router/      # LLM abstraction & OSS provider integration
│   │   ├── tools/             # Recipes, chores, routines
│   │   ├── rag/               # Vector search & ingestion
│   │   ├── data/              # Content for RAG
│   │   │   ├── seed/          # Parenting knowledge (markdown)
│   │   │   │   ├── safety/    # Choking hazards, home safety
│   │   │   │   ├── discipline/# Positive strategies, time-outs
│   │   │   │   ├── routines/  # Bedtime, morning routines
│   │   │   │   ├── development/# Milestones, red flags
│   │   │   │   └── tips/      # Picky eating, nutrition
│   │   │   └── recipes_seed.json  # Recipe data
│   │   ├── safety/            # Policy engine
│   │   ├── context/           # User context builder
│   │   ├── observability/     # OpenTelemetry
│   │   └── db/                # Models & migrations
│   ├── alembic/               # Database migrations
│   ├── scripts/               # Utility scripts
│   └── pyproject.toml         # Dependencies
├── evals/                     # Evaluation harness
│   ├── goldens/               # Test datasets
│   └── meals_ragas.py         # RAGAS eval script
├── tests/                     # Pytest tests
├── design/                    # Design system & tooling (Steps 20-22)
│   └── figma-plugin-parenting/  # Figma plugin for UI generation
│       ├── manifest.json      # Plugin configuration
│       └── code.js            # Plugin logic (generates 4 screens)
├── tools/                     # Design token tooling
│   ├── figma_export_tokens.py # Export tokens from Figma API
│   └── gen_designsystem_swift.py # Generate DesignSystem.swift
├── ios/DesignSystem/          # iOS design system
│   ├── tokens.json            # Design tokens from Figma
│   └── DesignSystem.swift     # Auto-generated SwiftUI design system
├── backend/design/            # Backend design tokens
│   └── tokens.json            # Design tokens (backend copy)
├── docker-compose.yml         # Service definitions
├── Makefile                   # Dev commands
└── .env.example               # Environment template
```

## Environment Variables

### Required
```bash
DATABASE_URL=postgresql+psycopg://app:app@db:5432/parenting
REDIS_URL=redis://redis:6379/0

# At least one LLM provider API key required:
OPENAI_API_KEY=sk-...          # Required for embeddings, optional for LLM
# OR
ANTHROPIC_API_KEY=sk-ant-...   # Optional
# OR
TOGETHER_API_KEY=tgp_...       # Optional (free tier OSS models)
```

### LLM Configuration
```bash
# Proprietary models
MODEL_PLANNING=openai/gpt-4o-mini
MODEL_SYNTHESIS=openai/gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-large  # Note: no provider prefix

# RAG Ingestion (Step 16)
EMBEDDING_PROVIDER=openai
EMBEDDING_DIM=3072
INGEST_CHUNK_SIZE=900
INGEST_CHUNK_OVERLAP=150
INGEST_MIN_WORDS=15

# Open-source models (use oss/ prefix)
# MODEL_SYNTHESIS=oss/meta-llama/Llama-3.1-8B-Instruct-Turbo

# OSS Provider Selection: hf_api | hf_endpoint | tgi | together
OSS_MODEL_PROVIDER=together

# HuggingFace Inference API (serverless)
HF_API_TOKEN=hf_xxx
HF_TEXT_MODEL=meta-llama/Llama-3.1-8B-Instruct

# Together AI
TOGETHER_API_KEY=tgp_xxx
TOGETHER_MODEL=meta-llama/Llama-3.1-8B-Instruct-Turbo

# Self-hosted TGI/vLLM (optional)
TGI_BASE_URL=https://your-tgi-host:port
```

### Safety & Budget
```bash
RUN_BUDGET_CENTS_DEFAULT=10
RUN_TOKEN_LIMIT_DEFAULT=2000
SAFETY_ENABLE=true
SAFETY_PII_REDACT=true
USER_MONTHLY_QUOTA=1000  # Monthly request limit per user (increased from 10)
```

### Admin & Operations
```bash
ADMIN_ALLOWLIST_USER_IDS=1,2  # Comma-separated list of admin user IDs
ONLINE_EVAL_SAMPLE_PCT=0.05   # Percentage of requests to evaluate (Step 14)
MEMORY_TTL_DAYS=90            # Default TTL for user memories (Step 17)
```

### Cost & Latency Controls (Step 19)
```bash
# Model Routing
ROUTING_CHEAP_MODEL=openai/gpt-4o-mini
ROUTING_EXPENSIVE_MODEL=openai/gpt-4o
ROUTING_PLANNER_CHEAP_THRESHOLD_CHARS=220
ROUTING_SYNTH_CHEAP_THRESHOLD_CHARS=160

# Redis Caching (Cross-User)
# Cache is shared across users but skipped for same user to ensure variety
# - Same user gets fresh results on repeated requests
# - Different users benefit from cache for cost savings
CACHE_ENABLE=true
CACHE_TTL_S=300                # 5 minutes
CACHE_MAX_PROMPT_CHARS=1200    # Don't cache very long prompts
```

### Design System Integration (Steps 20-22)
```bash
# Figma API Credentials (for Step 20: token export)
FIGMA_ACCESS_TOKEN=figd_xxx          # Figma personal access token
FIGMA_FILE_KEY=xxx                   # Figma file ID from URL
FIGMA_TOKENS_FRAME_NAME=TokensExport # Frame name containing tokens JSON

# Note: Step 21 (Swift generation) and Step 22 (Figma plugin) require no env vars
```

### Observability (Optional)
```bash
OTEL_ENABLE=true
OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp-gateway.yourvendor.com:4317
OTEL_SERVICE_NAME=parenting-assistant-api
OTEL_SERVICE_ENV=dev
```

## Database Schema

### Core Tables
- **users**: Apple SSO authentication
- **households**: Family profiles (adults, kids ages, allergies, cuisines)
- **agent_runs**: Execution tracking (graph, state, cost, duration, **token counts**, models used)
  - `input_tokens`, `output_tokens`, `total_tokens`: Per-request token tracking
  - `models_used`: JSON map of which models were called (e.g., `{"openai/gpt-4o-mini": 2}`)
- **rag_documents** (Step 16): pgvector embeddings for knowledge base
  - `doc_id`, `chunk_id`: Composite key for idempotent re-ingestion
  - `content`: Chunk text
  - `meta`: JSONB metadata (domain, source_path, version)
  - `embedding`: vector(3072) for similarity search

### Personalization & Memory (Step 17)
- **user_profiles**: User preferences and household data
  - `user_id`: Primary key, foreign key to users
  - `consent_ai`, `consent_analytics`: Boolean consent flags
  - `household`: JSONB (children, adults, dietary restrictions)
  - `pantry`: JSONB (staples, fresh items)
  - `schedule`: JSONB (dinner_time, bedtime, etc.)
  - `preferences`: JSONB (cuisine, cooking_time, complexity)
- **user_memories**: Long-term memory storage with TTL
  - `id`: Auto-incrementing primary key
  - `user_id`: Foreign key to user_profiles (CASCADE delete)
  - `kind`: Memory type (fact, preference, interaction, summary)
  - `key`: Optional key for organization
  - `value`: JSONB memory content
  - `created_at`, `expires_at`: Timestamp fields for TTL management

### Feedback & Metrics
- **feedback**: User signals (up/down/edit) with comments
- **run_metrics**: Performance tracking (latency, cost, model metadata)

## CI/CD

GitHub Actions workflow runs on PR:
1. PostgreSQL + Redis service containers
2. Install dependencies
3. Run migrations
4. Seed database & ingest recipes
5. Run pytest suite
6. Optional: RAGAS evaluations (if `EVAL_ENABLE=true`)

## Security

### Authentication & Authorization
- **JWT Authentication (RS256)**: All protected endpoints require valid JWT in `Authorization: Bearer <token>` header
- **Apple Sign In**: Authentication via `/v1/auth/apple` endpoint with Apple ID token verification
- **Admin Allowlist**: Admin endpoints restricted to user IDs in `ADMIN_ALLOWLIST_USER_IDS` env var
- **Token Refresh**: Automatic token refresh via `/v1/auth/refresh-v2` endpoint

### Protected Endpoints
All data-modifying and AI endpoints require authentication:
- `/v1/assist/stream` - AI assistant (user_id from JWT)
- `/v1/memory/*` - User profiles and memories
- `/v1/artifacts/*` - Saved meal plans and routines
- `/v1/households/*` - Household preferences
- `/v1/rag/search/*` - RAG search endpoints
- `/v1/routine-runs/*` - Routine tracking
- `/v1/grocery-sessions/*` - Shopping sessions
- `/v1/push/*` - Push notifications

### Public Endpoints (No Auth Required)
- `/v1/health` - Health check
- `/v1/auth/apple` - Authentication
- `/v1/auth/refresh-v2` - Token refresh

### Content Safety
- PII redaction (emails, phone numbers, addresses)
- Content filtering for medical/sensitive topics
- Age-appropriate content gates
- Budget caps to prevent API abuse

### Environment Variables for Security
```bash
# Required for production
ALLOWED_ORIGINS=https://your-app-domain.com  # CORS origins (no wildcard in prod)
JWT_PRIVATE_PEM=...                          # RS256 private key for JWT signing
JWT_PUBLIC_PEM=...                           # RS256 public key for JWT verification
ADMIN_ALLOWLIST_USER_IDS=1,2                 # Admin user IDs

# Optional
METRICS_BEARER_TOKEN=...                     # Protect /v1/metrics endpoint
```

## Performance

**Typical Latencies** (with Anthropic Claude 3.5 Sonnet):
- Meals mode: ~6-7s (recipe search + LLM synthesis)
- Chores mode: ~3-4s (scheduling + summary)
- Routines mode: ~3-4s (age-based generation)

**Cost Optimization**:
- **Redis caching (Step 19)**: 99% latency reduction on cache hits, 60-80% cost savings
- **Model routing**: Automatic selection between cheap and expensive models
- Token estimation with budget enforcement
- Fallback chains (Anthropic ↔ OpenAI ↔ OSS)
- Open-source models for development/testing (~free with Together AI)
- OpenAI GPT-4o-mini for production (~$0.00014/request)
- Vector search reduces LLM calls

## Roadmap

- [x] Step 1-2: Infrastructure & API foundation
- [x] Step 3: Meals planner with RAG
- [x] Step 4: Safety, budgets, multi-mode
- [x] Step 5: Feedback, evals, observability
- [x] Step 11: Observability & Monitoring (Grafana Cloud, Prometheus metrics)
- [x] Step 12: Data Ingestion & RAG Warm-Up (39 embeddings: recipes + parenting knowledge)
- [x] Step 13: Evaluation Harness & Quality Scoring (LLM judge, benchmarks)
- [x] Step 14: Token Tracking & Usage Analytics (cost monitoring, quotas, admin dashboard)
- [x] Step 15: Admin & Ops Endpoints (experiments, health checks, daily cost tracking)
- [x] Step 16a: Open-Source Model Integration (Together AI, HuggingFace, TGI, vLLM support)
- [x] Step 16b: RAG Ingestion v2 (pgvector, idempotent chunking, 3072-dim embeddings)
- [x] Step 17: Personalization & Memory API (user profiles, long-term memories, consent management)
- [x] Step 18: Multi-Agent Orchestrator (intent routing, 4 specialized agents including ChoresAgent, unified response format)
- [x] Step 19: Cost & Latency Controls (model routing, Redis caching, 99% latency reduction)
- [x] Step 20: Figma → Design Tokens Export (automated token extraction from Figma API)
- [x] Step 21: Swift Design System Generator (auto-generate DesignSystem.swift from tokens)
- [x] Step 22: Figma Plugin for UI Generation (programmatic screen creation in Figma)
- [x] Step 6: iOS client (Swift/SwiftUI - Sign in with Apple, SSE streaming)
- [x] Step 23A: SwiftUI Design System Implementation (DS tokens, shared components, 4 core screens)
- [x] Step 23B: Figma Design System Page (component library in Figma with buttons, cards, chat bubbles)
- [x] Step 24: Wire iOS UI to Backend Assist API (AssistClient, real streaming for Chat/Meals/Routines)
- [x] Step 25: AI Artifacts - Save & History (persistent storage for meal plans and routines)
- [x] Step 26B: Meal Generation Variance Improvements (semantic similarity checking, cuisine rotation, recipe randomization, enhanced LLM sampling, expanded seed data)
- [x] Step 29: Grocery Lists & Meal Planning Enhancements (automatic grocery generation, ingredient extraction, aisle categorization)
- [x] Step 30: Household Profile Management (default adults, structured schema, iOS integration, data migration)
- [x] Step 31: Assistant Personal Memory & Profile-Aware Planning (profile normalization, domain-scoped memories, personalized agents, allergy safety, memory writeback)
- [x] Automatic Token Refresh (JWT refresh endpoint, iOS background service, seamless re-authentication)
- [x] Step 40: Guided Onboarding & Beta Cohort Instrumentation (onboarding defaults, Prometheus metrics, completion tracking)
- [x] Step 42: Run Mode - Routine Run Tracking (routine execution API, streak calculation, progress tracking, completion stats)
- [x] Step 43: Grocery Checklist - Shopping Sessions (session management API, item check/skip, pantry sync on completion)
- [x] Step 44: Chat v2 - Streaming + Agent Cards (token streaming in all agents, artifact cards, mission chips, save from chat)
- [x] Multi-Turn Conversation Memory (conversation persistence, message history, context window)
- [x] Push Notifications Support (APNs integration, token management, preferences)
- [x] App Store Compliance Pages (support page, privacy policy)
- [x] Account Deletion (Guideline 5.1.1 - full data deletion with cascading deletes)
- [ ] Step 32+: Advanced features (etc.)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `make tests`
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: [https://github.com/ParentingAssistant/parenting-assistant-platform/issues](https://github.com/ParentingAssistant/parenting-assistant-platform/issues)
- Documentation: See `ChatGPTSteps/` for detailed implementation notes

---

**Built with Claude Code** 🤖

Co-Authored-By: Claude <noreply@anthropic.com>
