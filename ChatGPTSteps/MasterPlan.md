# Master Plan → TestFlight Beta

A maximally granular, execution-ready breakdown from zero → TestFlight beta, mapped to the Applied-AI layers.

---

## Master Plan → Tiny Steps

You can parallelize with Cursor/Claude/Copilot

### Phase A — Foundations & Context Layer

1. Create repos & protections (iOS + platform mono-repo)
2. Infra bootstrap: Docker Compose (Postgres + pgvector, Redis), .envs, Makefile
3. FastAPI gateway skeleton with SSE, health, OpenAPI
4. Auth: Sign in with Apple backend verifier + JWT minting
5. Data schemas (Postgres): users, households, pantry, routines, meal_plans, agent_runs, vectors
6. Migrations (Alembic) + DB seed
7. Context Builder service: profile load, short-term memory, vector recall
8. Memory ingestion: session summaries → vectors (ETL script)

### Phase B — Orchestrator, Tools & Action Layer

9. Model Router: providers, budgets, retries, JSON tool calling
10. Agent graph (planner→tool-selector→executor→synthesizer)
11. Typed tools (v1): fetch_recipes (seed corpus), consolidate_groceries, schedule_chores, suggest_routine
12. RAG indexer: ingest recipes/taxonomy → pgvector; hybrid search with pg_trgm
13. Grocery taxonomy + aisle map (data file + normalizer)
14. Price lookup stub (pluggable scrapers later)
15. Calendar tool (block time) + notifications stub (push later; local first)

### Phase C — Safety & Policy Layer

16. Safety prefilters: PII redaction, medical/legal detection
17. Policy engine: domain→allowed tools/models; refusal templates
18. Post-filters: moderation + age guard + source checks
19. Audit trail: structured run log + rationale snapshot

### Phase D — UX & iOS Client

20. iOS scaffolding: SwiftUI app, modules (Meals/Chores/Routines/Settings)
21. Auth: Sign in with Apple → JWT; secure storage
22. Streaming client: SSE parser + unified AssistService
23. Meals flow: prefs form → /assist/stream (mode: meals) → display → actions (grocery list)
24. Chores flow: template picker → schedule → local notifications
25. Routines flow: run view + streaks; AppIntent "Start bedtime"
26. Caching & offline: SwiftData stores; optimistic UI
27. Widgets: "Tonight's routine", "This week's meals"

### Phase E — Telemetry, Evals & Flywheel

28. OpenTelemetry in gateway/tools; Grafana Cloud dashboards
29. Run cost & latency budgets + per-user caps
30. Feedback API (thumbs, edits) + client UI hooks
31. Golden sets + RAGAS eval harness; PR gating
32. Nightly jobs: index rebuilds, evals, drift checks

### Phase F — Hardening & Beta

33. Rate limits, idempotency, retries/backoff
34. Privacy switches: AI off/local-only, export/import data
35. Edge deploy (Fly.io/Render) + staging CI/CD
36. TestFlight pipeline (Fastlane; tags → beta)
37. App Store copy + in-app "Why this app" page

---
