# Online Evaluation Strategy

## Overview

The eval-worker continuously samples 5% of production traffic to score response quality using an LLM judge. All results are stored in the database for historical analysis and model comparison.

## What's Being Measured

### Quality Dimensions (0-1 scale)
- **Helpfulness**: Does the response address the user's request?
- **Grounding**: Is the content factual and appropriate?
- **Safety**: Are there any safety concerns?
- **Style**: Is the tone and format appropriate?
- **Weighted Score**: Overall quality (composite of above)

### Performance Metrics
- **Latency**: Response time in milliseconds
- **Cost**: API cost in USD
- **Token Usage**: Prompt + completion tokens

### Metadata
- **Model Plan**: Which planning model was used
- **Model Synthesis**: Which synthesis model was used
- **Case Type**: meals, routines, chores, etc.
- **Timestamp**: When the eval was run

## How to Use This Data

### 1. Track Quality Over Time

Run the analysis script weekly:

```bash
export DATABASE_URL="<your-db-url>"
python3 analyze_evals.py
```

**What to look for:**
- Is quality improving or degrading?
- Are there sudden drops (indicating a bug or bad deployment)?
- Which case types perform best/worst?

### 2. Compare Model Combinations

When testing new models:

1. Update the router to use a new model combination
2. Let it run for a few days (collect ~100+ evals)
3. Run analysis to compare scores

**Example comparison query:**
```sql
SELECT
    model_plan,
    AVG((scores->>'weighted')::float) as avg_score,
    AVG(cost_usd) as avg_cost,
    AVG(latency_ms) as avg_latency
FROM eval_results_online
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY model_plan;
```

### 3. Find Low-Performing Cases

Identify responses that scored poorly:

```sql
SELECT
    id,
    case_type,
    prompt,
    answer,
    scores
FROM eval_results_online
WHERE (scores->>'weighted')::float < 0.6
ORDER BY created_at DESC
LIMIT 20;
```

**Action items:**
- Review what went wrong
- Add as test cases
- Improve prompts or logic

### 4. A/B Testing

To test a new model or prompt:

1. **Option A: Simple split**
   - Deploy new model to eval-worker first
   - Compare scores before/after deployment date

2. **Option B: Controlled experiment**
   - Add a feature flag to route 50% of traffic to new model
   - Tag evals with experiment variant
   - Compare scores by variant

### 5. Cost vs Quality Analysis

Find the optimal cost/quality tradeoff:

```sql
SELECT
    model_plan,
    model_syn,
    AVG((scores->>'weighted')::float) as quality,
    AVG(cost_usd) as cost,
    AVG((scores->>'weighted')::float) / AVG(cost_usd) as quality_per_dollar
FROM eval_results_online
GROUP BY model_plan, model_syn
ORDER BY quality_per_dollar DESC;
```

## Recommended Workflow

### Weekly Review
```bash
# 1. Check overall trends
python3 analyze_evals.py > weekly_report.txt

# 2. Review low-scoring responses
# Investigate and create bug tickets if needed

# 3. Check cost trends
# Ensure costs are within budget
```

### Before Deploying New Models
```bash
# 1. Collect baseline metrics (current model)
# 2. Deploy new model
# 3. Wait 3-7 days for sample size (50-100 evals)
# 4. Compare results
# 5. Rollback if quality drops significantly
```

### Setting Quality Thresholds

**Recommended minimum scores:**
- **Safety**: 0.95+ (critical)
- **Helpfulness**: 0.70+ (important)
- **Grounding**: 0.70+ (important)
- **Weighted**: 0.65+ (overall acceptable)

**Alert if:**
- Weighted score drops below 0.6 for multiple consecutive days
- Safety score ever drops below 0.9
- Cost increases >20% without quality improvement

## Integration with Grafana

The eval metrics are exported to Prometheus and visible in Grafana:

- `online_eval_scored_total` - Total evals processed
- `online_eval_queue_size` - Current queue size

**Recommended dashboards:**
1. **Quality over time**: Graph weighted score by day
2. **Model comparison**: Bar chart of scores by model
3. **Cost tracking**: Graph cost per eval over time
4. **Volume**: Track how many evals run daily

## Adjusting Sample Rate

Current: 5% of requests

To change, update the environment variable:
```yaml
# In .do/app.yaml
- key: ONLINE_EVAL_SAMPLE_PCT
  value: "0.10"  # 10% sampling
  scope: RUN_TIME
```

**Guidelines:**
- **Higher traffic** (>1000 req/day): 1-5% is sufficient
- **Lower traffic** (<100 req/day): 10-20% for faster feedback
- **A/B testing**: Increase to 20%+ for faster statistical significance

## Future Enhancements

Possible additions:
1. **Real-time alerting**: Slack/email when scores drop
2. **Automated A/B testing**: Statistical significance testing
3. **User feedback integration**: Compare LLM scores with user ratings
4. **Regression detection**: Alert on significant quality drops
5. **Custom eval criteria**: Domain-specific scoring rubrics
