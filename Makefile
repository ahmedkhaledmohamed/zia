.PHONY: up down logs migrate autogen seed seed_context ingest_recipes
up: ; docker compose up -d --build
down: ; docker compose down
logs: ; docker compose logs -f api
migrate: ; docker compose exec api alembic upgrade head
autogen: ; docker compose exec api alembic revision --autogenerate -m "auto"
seed: ; docker compose exec api python -m scripts.seed
seed_context: ; docker compose exec api python -m scripts.seed_context
ingest_recipes: ; docker compose exec api python -m gateway.rag.ingest
