# RAG Recipe Ingestion

This directory contains scripts for ingesting recipe and knowledge data into the RAG (Retrieval-Augmented Generation) system.

## Quick Start

### Local Development

```bash
# Using Docker Compose
make rag.ingest

# Or directly
docker compose exec api python -m scripts.ingest_meal_recipes
```

### Production (DigitalOcean App Platform)

#### Option 1: Via Console (Recommended)

1. Go to DigitalOcean App Platform console
2. Navigate to your app → Components → api
3. Click "Console" tab
4. Run:
   ```bash
   python -m scripts.ingest_meal_recipes
   ```

#### Option 2: Via doctl CLI

```bash
# Get your app ID
doctl apps list

# Run command in production container
doctl apps exec <app-id> --component api -- python -m scripts.ingest_meal_recipes
```

#### Option 3: Via Migration (Automatic on deploy)

The migration `2025_11_19_000001_ingest_meal_planning_recipes.py` will automatically run the ingestion script when you deploy.

To trigger it:
```bash
# Push to main branch (auto-deploy enabled)
git push origin main

# Or force a rebuild
doctl apps create-deployment <app-id> --force-rebuild
```

## What Gets Ingested

The `ingest_meal_recipes.py` script ingests the following files into the `rag_documents` table:

- `gateway/data/seed/meal_planning.md` - Basic meal planning tips, proteins, vegetables, grains
- `gateway/data/seed/feeding_safety.md` - Feeding safety guidelines

Each file is:
1. Split into chunks (~900 characters with 150 char overlap)
2. Embedded using OpenAI's `text-embedding-3-large` (3072 dimensions)
3. Stored in PostgreSQL with pgvector extension

## Verifying Ingestion

After running the script, check the database:

```sql
-- Count documents by domain
SELECT meta->>'domain' as domain, COUNT(*) as chunks
FROM rag_documents
GROUP BY meta->>'domain'
ORDER BY domain;

-- Should see:
-- meal_planning | 3-5 (depending on file size)
-- routines      | X
-- ...
```

Or via the script output - it prints a summary at the end.

## Troubleshooting

### "No meal_planning recipes found"

If you query `rag_documents` and see no `meal_planning` domain:

1. Check if seed files exist:
   ```bash
   ls -la gateway/data/seed/
   # Should show: meal_planning.md, feeding_safety.md
   ```

2. Run ingestion manually:
   ```bash
   python -m scripts.ingest_meal_recipes
   ```

3. Check for errors in output

### "Embedding API rate limit"

The script uses OpenAI's embedding API. If you hit rate limits:

- Wait a few seconds and retry
- The script is idempotent (safe to re-run)

### "Database connection failed"

Ensure `DATABASE_URL` environment variable is set:

```bash
echo $DATABASE_URL
# Should print: postgresql://...
```

## Architecture

```
┌─────────────────────┐
│  Seed Files (.md)   │
│  gateway/data/seed/ │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────┐
│ scripts/ingest_meal_    │
│ recipes.py              │
│                         │
│ 1. Load files           │
│ 2. Chunk text           │
│ 3. Embed chunks         │
│ 4. Upsert to DB         │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│  PostgreSQL + pgvector  │
│  rag_documents table    │
│                         │
│  - doc_id, chunk_id     │
│  - content (text)       │
│  - embedding (vector)   │
│  - meta (jsonb)         │
└─────────────────────────┘
           │
           ▼
┌─────────────────────────┐
│  MealPlannerAgent       │
│  embed_and_retrieve()   │
└─────────────────────────┘
```

## Related Files

- `gateway/rag/ingest.py` - Core ingestion logic
- `gateway/rag/retrieve.py` - Vector similarity search
- `gateway/agents/meal_agent.py` - Uses RAG for meal planning
- `gateway/alembic/versions/2025_11_19_000001_*.py` - Migration that calls this script
