.PHONY: up down logs migrate autogen seed seed_context ingest_recipes smoke_meals smoke_chores smoke_routines evals tests run-prod test-rate eval.run eval.push figma.tokens designsystem.swift designsystem.all
up: ; docker compose up -d --build
down: ; docker compose down
logs: ; docker compose logs -f api
migrate: ; docker compose exec api alembic upgrade head
autogen: ; docker compose exec api alembic revision --autogenerate -m "auto"
seed: ; docker compose exec api python -m scripts.seed
seed_context: ; docker compose exec api python -m scripts.seed_context
ingest_recipes: ; docker compose exec api python -m gateway.rag.ingest

# M1.3: Recipe generation and validation
generate_recipes: ; docker compose exec api python -m scripts.generate_recipes
validate_recipes: ; docker compose exec api python -m scripts.validate_recipes --all
ingest_all: ; docker compose exec -e RECIPE_SOURCE=all api python -m gateway.rag.ingest

# Step 16: RAG Ingestion v2
rag.ingest:
	@INGEST_SRC=${SRC:-gateway/data/seed} docker compose exec -e INGEST_SRC api python -m gateway.rag.ingest

# Step 8: Production-like deployment
run-prod: ; docker compose -f docker-compose.yml up -d --build api

# Step 8: Test rate limiting
test-rate:
	@echo "Testing rate limit (30 req/min)..."
	@for i in {1..35}; do \
		curl -s -o /dev/null -w "Request $$i: %{http_code}\n" localhost:8000/v1/health; \
	done

smoke_meals:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Plan dinners next week kid-friendly, avoid nuts","mode":"meals"}'
smoke_chores:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Set a 2-week tidy routine at 6pm weekdays","mode":"chores"}'
smoke_routines:
	@curl -N -X POST localhost:8000/v1/assist/stream -H 'content-type: application/json' \
	  -d '{"user_id":1,"goal":"Bedtime in 20 minutes, calm and screen-free","mode":"routines"}'
evals:
	docker compose exec api python -m evals.meals_ragas || true
tests:
	pytest -q || true

# Step 13: Evaluation harness
eval.run:
	python -m eval.run_eval

eval.push:
	python -m eval.export_metrics $(FILE) $(PUSHGW)

# Step 14: Usage tracking
usage.user:
	@curl -s "localhost:8000/v1/users/$(USER_ID)/usage?days=$(DAYS)" | jq

usage.admin:
	@curl -s "localhost:8000/v1/admin/stats?days=$(DAYS)" | jq

usage.db:
	@docker compose exec db psql -U app -d parenting -c \
		"SELECT user_id, COUNT(*) as runs, SUM(total_tokens) as tokens, SUM(cost_cents) as cost_cents FROM agent_runs GROUP BY user_id ORDER BY tokens DESC;"

# Step 17: Profile & Memory helpers
profile.get:
	@curl -s "localhost:8000/v1/memory/profile" -H "Authorization: Bearer $(TOKEN)" | jq

profile.update:
	@curl -s -X PATCH "localhost:8000/v1/memory/profile" -H "Authorization: Bearer $(TOKEN)" -H "Content-Type: application/json" -d '$(DATA)' | jq

memory.list:
	@curl -s -X POST "localhost:8000/v1/memory/query" -H "Authorization: Bearer $(TOKEN)" -H "Content-Type: application/json" -d '{"limit": $(LIMIT:-20)}' | jq

memory.add:
	@curl -s -X POST "localhost:8000/v1/memory/upsert" -H "Authorization: Bearer $(TOKEN)" -H "Content-Type: application/json" -d '$(DATA)' | jq

profile.db:
	@docker compose exec db psql -U app -d parenting -c \
		"SELECT user_id, consent_ai, consent_analytics, created_at FROM user_profiles ORDER BY created_at DESC LIMIT 10;"

memory.db:
	@docker compose exec db psql -U app -d parenting -c \
		"SELECT id, user_id, kind, key, created_at, expires_at FROM user_memories WHERE user_id=$(USER_ID) ORDER BY id DESC LIMIT 20;"

# Step 20: Figma → Design Tokens Export
figma.tokens:
	python3 tools/figma_export_tokens.py

# Step 21: Generate DesignSystem.swift from tokens
designsystem.swift:
	python3 tools/gen_designsystem_swift.py

# Combined: Figma → Swift in one command
designsystem.all: figma.tokens designsystem.swift
