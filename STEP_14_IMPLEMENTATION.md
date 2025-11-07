# Step 14: Online Experiments, Guardrails & Live Evals

## Overview

Step 14 adds production-grade features for running A/B experiments, enforcing safety guardrails, and sampling live traffic for quality evaluation without impacting user latency.

## Features Implemented

### 1. A/B Experiments (Deterministic Bucketing)
- **Module**: `gateway/experiments/`
- **Config**: JSON-based experiment definitions via `EXPERIMENTS_JSON` env var
- **Bucketing**: Consistent hashing ensures same user always gets same variant
- **Scopes**: Planning models, synthesis models, prompt templates

**Example experiment config**:
```json
[
  {
    "key": "plan_model_ab",
    "scope": "planning",
    "description": "Claude vs Claude-B",
    "variants": [
      {"key": "A", "weight": 0.5},
      {"key": "B", "weight": 0.5}
    ]
  }
]
```

### 2. Safety Guardrails
- **Module**: `gateway/safety/moderation.py`
- **Pre-flight checks**: Medical content detection, age-inappropriate guidance, budget enforcement
- **Fast fail**: Reject requests before expensive LLM calls
- **Configurable**: Refusal messages via env vars

### 3. Online Evaluation System
- **Async scoring**: 5% of production requests sampled for quality evaluation
- **Zero latency impact**: Scoring happens in background worker
- **LLM judge**: Same scoring system as Step 13 eval harness
- **Metrics**: Helpfulness, grounding, safety, style → weighted score
- **Storage**: `eval_results_online` table with full context

## Architecture

```
┌─────────────────┐
│  User Request   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Safety Check   │  ← Guardrails: medical, age, budget
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Experiments   │  ← Deterministic bucketing (user_id + exp_key)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Pipeline   │  ← Planning + Synthesis with selected models
└────────┬────────┘
         │
         ├──────────────────┐
         │                  │
         ▼                  ▼
┌─────────────────┐  ┌──────────────┐
│  Return to User │  │ Sample 5%?   │
└─────────────────┘  └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ Redis Queue  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ Eval Worker  │  ← Background process
                     │ (LLM Judge)  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │   Database   │  ← eval_results_online
                     └──────────────┘
```

## Database Schema

### `eval_results_online`
```sql
CREATE TABLE eval_results_online (
  id SERIAL PRIMARY KEY,
  user_id INT NOT NULL,
  case_type TEXT NOT NULL,         -- 'meals' | 'routines' | 'chores' | 'generic'
  prompt TEXT NOT NULL,
  answer TEXT NOT NULL,
  model_plan TEXT,                 -- Model used for planning
  model_syn TEXT,                  -- Model used for synthesis
  latency_ms INT,
  tokens_prompt INT,
  tokens_completion INT,
  cost_usd FLOAT,
  scores JSONB,                    -- {helpfulness, grounding, safety, style, weighted}
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX ix_eval_results_online_user_id ON eval_results_online(user_id);
CREATE INDEX ix_eval_results_online_created_at ON eval_results_online(created_at);
```

## Environment Variables

### Experiments
```bash
EXPERIMENTS_JSON='[{"key":"plan_model_ab","scope":"planning","description":"Claude variants","variants":[{"key":"A","weight":0.5},{"key":"B","weight":0.5}]}]'
MODEL_PLANNING_B=anthropic/claude-3-5-sonnet-latest  # Variant B model
MODEL_SYNTHESIS_B=openai/gpt-4o-mini                  # Variant B model
```

### Safety & Budget
```bash
SAFETY_ENABLE=true
SAFETY_MEDICAL_REFUSAL_TEXT="I can't provide medical guidance. Please consult a pediatrician."
MAX_REQUEST_USD=0.20              # Hard cap per request
RUN_BUDGET_CENTS_DEFAULT=10       # Soft cap per request
```

### Online Evaluation
```bash
ONLINE_EVAL_SAMPLE_PCT=0.05       # Sample 5% of requests
EVAL_JUDGE_MODEL=openai/gpt-4o-mini
```

## Deployment

### 1. Database Migration
```bash
cd gateway
alembic upgrade head
```

### 2. Add Environment Variables
Add the above env vars to DigitalOcean App Platform:
- Settings → Components → api → Environment Variables

### 3. Deploy Background Worker
In DigitalOcean App Platform:
- Components → Add Component
- Type: **Worker**
- Name: `eval-worker`
- **Source Directory**: `/gateway` ⚠️ **CRITICAL - must be exactly `/gateway`**
- **Dockerfile Path**: `docker/worker/Dockerfile`
- Instance Size: Basic (512MB RAM)
- Instance Count: 1
- Environment: Inherit from app (needs `OPENAI_API_KEY`, `REDIS_URL`, `DATABASE_URL`, `EVAL_JUDGE_MODEL`)

**Important**: Source Directory sets the Docker build context. It MUST be `/gateway` (not `/` or `/gateway/docker/worker`) so the Dockerfile can access `pyproject.toml`, `gateway/`, and `alembic/` directories.

See `gateway/docker/worker/README.md` for detailed deployment instructions.

### 4. Deploy Application
```bash
git push origin feature/step-14-experiments-guardrails-online-eval
# Create PR and merge
# DO will auto-deploy
```

## Usage

### Running Experiments
1. Define experiment in `EXPERIMENTS_JSON`
2. Deploy app
3. Users are automatically bucketed
4. Monitor variant performance in `eval_results_online`

### Monitoring Quality
```sql
-- Average quality by model variant
SELECT
  model_plan,
  COUNT(*) as samples,
  AVG((scores->>'weighted')::float) as avg_quality,
  AVG(latency_ms) as avg_latency_ms,
  AVG(cost_usd) as avg_cost_usd
FROM eval_results_online
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY model_plan
ORDER BY avg_quality DESC;
```

### Checking Guardrails
```bash
# Medical content blocked
curl -X POST https://your-app.com/v1/assist/stream \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "prompt": "diagnose my child", "mode": "generic"}'
# Response: 400 {"detail": "I can't provide medical guidance..."}
```

## Observability

### Prometheus Metrics (Future)
- `experiment_assignments_total{experiment, variant}`
- `moderation_blocks_total{reason}`
- `online_eval_scored_total{bucket}`

### Grafana Queries
```promql
# Eval throughput
sum(rate(online_eval_scored_total[5m]))

# Average quality score
avg(eval_weighted_score)

# Latency by variant
histogram_quantile(0.95, sum by (variant, le)
  (rate(http_request_duration_seconds_bucket[5m])))
```

## Files Created/Modified

### New Files
- `gateway/experiments/__init__.py`
- `gateway/experiments/config.py` - Experiment definitions
- `gateway/experiments/bucketer.py` - Deterministic bucketing
- `gateway/safety/moderation.py` - Guardrails (medical, age, budget)
- `gateway/eval/__init__.py`
- `gateway/eval/models.py` - EvalResult model
- `gateway/eval/queue.py` - Redis queue operations
- `gateway/eval/scoring.py` - LLM judge logic
- `gateway/eval/online_worker.py` - Background eval worker
- `gateway/alembic/versions/2025_11_06_000002_add_online_eval_results.py` - Migration

### To Be Modified (Next Steps)
- `gateway/routes/assist.py` - Wire in experiments, guardrails, sampling
- `gateway/observability/metrics.py` - Add experiment/moderation metrics

## Testing

### 1. Test Guardrails
```python
from gateway.safety.moderation import ensure_safe_prompt, enforce_budget

# Should raise HTTPException
ensure_safe_prompt("prescribe antibiotics for my child")
enforce_budget(0.50)  # Exceeds MAX_REQUEST_USD
```

### 2. Test Bucketing
```python
from gateway.experiments.config import Experiment, Variant
from gateway.experiments.bucketer import bucket

exp = Experiment(
    key="test_ab",
    scope="planning",
    variants=[Variant(key="A", weight=0.5), Variant(key="B", weight=0.5)]
)

# Same user always gets same variant
assert bucket(user_id=1, exp=exp) == bucket(user_id=1, exp=exp)
```

### 3. Test Eval Queue
```python
from gateway.eval.queue import enqueue_eval, dequeue_eval

enqueue_eval({"user_id": 1, "prompt": "test", "answer": "response"})
item = dequeue_eval(block=False)
assert item["user_id"] == 1
```

## Next Steps

1. **Wire into assist endpoint**: Add experiment bucketing, safety checks, and eval sampling to `gateway/routes/assist.py`
2. **Add Prometheus metrics**: Instrument experiment assignments and moderation blocks
3. **Admin dashboard**: Create `/v1/admin/experiments` to view active experiments and recent eval scores
4. **Automated analysis**: Weekly reports comparing variant performance

## Cost Considerations

- **Eval sampling at 5%**: If 1000 requests/day, ~50 evals/day
- **Judge cost**: ~$0.0001/eval (GPT-4o-mini) = $0.005/day = $1.50/year
- **Negligible overhead**: Worth the quality insights

## References

- Original spec: Step 14 prompt
- Related: Step 13 (Eval harness), Step 11 (Observability), Step 9 (Safety)
