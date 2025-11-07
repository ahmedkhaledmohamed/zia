# Online Evaluation Worker

Background worker for asynchronous online evaluation scoring using LLM judge.

## What it does

- Consumes eval requests from Redis queue (`online_eval_queue`)
- Scores responses using LLM judge (GPT-4o-mini)
- Persists results to `eval_results_online` database table
- Tracks metrics in Prometheus

## DigitalOcean Deployment

### 1. Add Worker Component

In DigitalOcean App Platform:

1. Go to your app → **Components** → **Add Component**
2. Select: **Worker**
3. Configure:
   - **Name**: `eval-worker`
   - **Source Directory**: `/` ⚠️ **IMPORTANT - repository root**
   - **Dockerfile Path**: `docker/worker/Dockerfile`
   - **Instance Size**: Basic (512MB RAM is sufficient)
   - **Instance Count**: 1

**Critical**: The Source Directory MUST be `/` (repository root). This sets the Docker build context so the Dockerfile can access `gateway/pyproject.toml`, `gateway/gateway/`, and `gateway/alembic/` directories.

### 2. Environment Variables

The worker inherits environment variables from the app. Required:

- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `OPENAI_API_KEY` - For LLM judge
- `EVAL_JUDGE_MODEL` - Default: `openai/gpt-4o-mini`

Optional:
- `ANTHROPIC_API_KEY` - If using Anthropic models

### 3. Deploy

After adding the component, deploy the app. The worker will:
- Start automatically
- Block waiting for items in Redis queue
- Process eval requests as they arrive (5% sampling)

## Local Testing

```bash
# Build worker image (from repository root)
docker build -f docker/worker/Dockerfile -t eval-worker .

# Run worker (requires Redis and Postgres)
docker run --rm \
  -e DATABASE_URL="postgresql://..." \
  -e REDIS_URL="redis://..." \
  -e OPENAI_API_KEY="sk-..." \
  eval-worker
```

## Monitoring

Check worker logs in DigitalOcean:
```
eval_worker_started judge_model=openai/gpt-4o-mini
eval_scored user_id=1 weighted=0.85 helpfulness=0.9 grounding=0.8
```

Query results:
```sql
SELECT
  model_plan,
  COUNT(*) as samples,
  AVG((scores->>'weighted')::float) as avg_quality
FROM eval_results_online
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY model_plan;
```
