# ChatGPT Steps - Development Guide

This directory contains the step-by-step development plan for the Parenting Assistant Platform.

## Files

- **[MasterPlan.md](./MasterPlan.md)** - Complete roadmap from zero to TestFlight beta
- **[Step1.md](./Step1.md)** - Platform skeleton setup (Docker, FastAPI, PostgreSQL) ✅ COMPLETED
- **[STEP_28_DELETE_ARTIFACTS.md](./STEP_28_DELETE_ARTIFACTS.md)** - Delete artifacts API ✅ COMPLETED
- **[STEP_29_VIEW_ARTIFACT_DETAILS.md](./STEP_29_VIEW_ARTIFACT_DETAILS.md)** - View artifact details ✅ COMPLETED
- **[STEP_30_HOUSEHOLD_PROFILES.md](./STEP_30_HOUSEHOLD_PROFILES.md)** - Household profiles ✅ COMPLETED
- **[STEP_31_ASSISTANT_PERSONAL_MEMORY.md](./STEP_31_ASSISTANT_PERSONAL_MEMORY.md)** - Personal memory system ✅ COMPLETED
- **[STEP_32_UNIFIED_PLANNING_AGENT.md](./STEP_32_UNIFIED_PLANNING_AGENT.md)** - Unified planning orchestrator ✅ COMPLETED
- **[STEP_33_WEEKLY_CHORE_CHART.md](./STEP_33_WEEKLY_CHORE_CHART.md)** - Weekly chore chart & artifacts ✅ COMPLETED

## Progress

### ✅ Phase A — Foundations & Context Layer

1. ✅ Create repos & protections
2. ✅ Infra bootstrap (Docker Compose, Postgres + pgvector, Redis)
3. ✅ FastAPI gateway skeleton with SSE, health, OpenAPI
4. ✅ Auth: JWT support with Apple Sign In
5. ✅ Data schemas (users, households, agent_runs)
6. ✅ Migrations (Alembic) + DB seed
7. ⏳ Context Builder service
8. ⏳ Memory ingestion

### ⏳ Phase B — Orchestrator, Tools & Action Layer

9. ⏳ Model Router
10. ⏳ Agent graph
11. ⏳ Typed tools (v1)
12. ⏳ RAG indexer
13. ⏳ Grocery taxonomy
14. ⏳ Price lookup stub
15. ⏳ Calendar tool

### ⏳ Phase C — Safety & Policy Layer

16-19. ⏳ Safety, policy, and audit systems

### ⏳ Phase D — UX & iOS Client

20-27. ⏳ iOS app development

### ⏳ Phase E — Telemetry, Evals & Flywheel

28-32. ⏳ Observability and evaluation

### ⏳ Phase F — Hardening & Beta

33-37. ⏳ Production hardening and TestFlight

## Quick Start

See [Step1.md](./Step1.md) for the initial setup instructions.

```bash
# Start the platform
make up

# Run migrations
make migrate

# Seed database
make seed

# View logs
make logs
```

## Next Steps

Ready for Step 2? This will add:
- pgvector extension
- Context tables for memory and RAG
- Model router for multi-provider LLM support
- Agent graph with real planner→tool flow
