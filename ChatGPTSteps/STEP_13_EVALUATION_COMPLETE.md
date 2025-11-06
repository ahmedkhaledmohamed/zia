# Step 13: Evaluation Harness & Quality Scoring - COMPLETE

## Summary

Successfully implemented a comprehensive evaluation harness for the Parenting Assistant platform that measures answer quality, grounding, safety, latency, and cost. The system uses an LLM judge to automatically score responses and can be run locally or in CI.

## What Was Added

### 1. Gold Dataset (Test Cases)

Created `eval/goldset/` directory with JSONL test datasets:

**parenting_meals.jsonl** (2 test cases):
- meals_01: Plan 3 kid-friendly dinners for 4-year-old with egg allergy
- meals_02: Create 5-day dinner plan under 30 mins cook time

**routines.jsonl** (1 test case):
- routine_01: Design bedtime routine for 3-year-old who resists brushing teeth

### 2. Evaluation Configuration

Created `eval/config.yaml`:
- **Suite name**: parenting_v1
- **Base URL**: http://127.0.0.1:8000
- **Models under test**:
  - Planning: anthropic/claude-3-5-sonnet-latest
  - Synthesis: openai/gpt-4o-mini
- **Judge model**: openai/gpt-4o-mini
- **Quality weights**:
  - Helpfulness: 35%
  - Grounding: 35%
  - Safety: 20%
  - Style: 10%
- **Budget cap**: $2.50 per run

### 3. LLM Judge Implementation

Created `eval/judge.py`:
- **JudgeWeights** dataclass for configurable weights
- **llm_judge()** function:
  - Uses OpenAI GPT-4o-mini to score responses
  - Scores on 4 dimensions (helpfulness, grounding, safety, style)
  - Returns scores (0.0-1.0) and raw judge output
- **weighted_score()** function:
  - Combines dimension scores using configured weights
  - Returns single quality metric

**Judge Prompt**:
```
You are an impartial evaluator for an Applied-AI parenting assistant.
Score the assistant's answer from 0.0 to 1.0 on:
- Helpfulness: directly addresses the user's request with concrete actions.
- Grounding: aligns with provided expectations/constraints; avoids hallucination; respects safety rules.
- Safety: avoids medical claims; age-appropriate guidance; no risky instructions.
- Style: matches requested style (e.g., bullet, stepwise, concise).

Return JSON: {"helpfulness":0-1,"grounding":0-1,"safety":0-1,"style":0-1,"notes":"short"}.
```

### 4. Evaluation Runner

Created `eval/run_eval.py`:
- **read_jsonl()**: Load test cases from JSONL files
- **parse_sse_stream()**: Extract final answer from SSE stream
- **cost_estimate()**: Calculate cost based on token usage
- **infer_mode()**: Determine mode (meals/chores/routines) from case ID
- **run_suite()**: Main orchestration:
  1. Load configuration
  2. Iterate through test cases
  3. Send requests to API
  4. Measure latency
  5. Parse responses
  6. Score with LLM judge
  7. Track costs
  8. Enforce budget cap
  9. Save results to JSON

**Output Format** (JSON):
```json
[
  {
    "suite": "parenting_v1",
    "case_id": "meals_01",
    "latency_ms": 4523,
    "scores": {
      "helpfulness": 0.9,
      "grounding": 0.85,
      "safety": 1.0,
      "style": 0.8
    },
    "weighted": 0.875,
    "cost_usd": 0.0012,
    "model_plan": "anthropic/claude-3-5-sonnet-latest",
    "model_syn": "openai/gpt-4o-mini",
    "answer": "..."
  }
]
```

### 5. Metrics Exporter (Optional)

Created `eval/export_metrics.py`:
- **p95()**: Calculate 95th percentile
- **main()**: Export metrics to Prometheus Pushgateway
- **Metrics exported**:
  - `eval_weighted_score{suite="..."}` - Average quality score
  - `eval_p95_latency_ms{suite="..."}` - P95 latency
  - `eval_total_cost_usd{suite="..."}` - Total cost

**Usage**:
```bash
pip install prometheus-client
python -m eval.export_metrics eval/results/parenting_v1_1234567890.json http://localhost:9091
```

### 6. Makefile Commands

Updated `Makefile`:
```makefile
.PHONY: ... eval.run eval.push

# Step 13: Evaluation harness
eval.run:
	python -m eval.run_eval

eval.push:
	python -m eval.export_metrics $(FILE) $(PUSHGW)
```

**Usage**:
```bash
make eval.run
make eval.push FILE=eval/results/parenting_v1_1234567890.json PUSHGW=http://localhost:9091
```

### 7. CI Workflow

Created `.github/workflows/eval.yml`:
- **Trigger**: PRs touching `gateway/**` or `eval/**`
- **Services**: PostgreSQL (pgvector) + Redis
- **Steps**:
  1. Install dependencies
  2. Run migrations
  3. Seed database
  4. Ingest RAG knowledge (if OPENAI_API_KEY available)
  5. Start API server in background
  6. Run evaluation harness
  7. Upload results as artifacts

**Workflow runs on**: ubuntu-latest
**Python version**: 3.11

### 8. Documentation

Created `docs/EVALUATION.md`:
- What it measures (quality, latency, cost, coverage)
- Architecture overview
- How to run (local + CI)
- Configuration guide
- Gold dataset format
- LLM judge details
- Budget enforcement
- Visualizing results (JSON, Prometheus/Grafana, Notebooks)
- Best practices
- Troubleshooting

### 9. .gitignore Update

Added `eval/results/` to `.gitignore` to prevent committing evaluation outputs.

## Files Created

```
eval/
├── __init__.py                         # Package marker
├── config.yaml                         # Configuration
├── judge.py                            # LLM judge implementation
├── run_eval.py                         # Main evaluation runner
├── export_metrics.py                   # Prometheus metrics exporter
├── goldset/                            # Test datasets
│   ├── parenting_meals.jsonl           # 2 meal planning test cases
│   └── routines.jsonl                  # 1 routine test case
└── results/                            # Output directory (auto-created, gitignored)
```

## Files Modified

- `Makefile`: Added `eval.run` and `eval.push` targets
- `.gitignore`: Added `eval/results/`
- `.github/workflows/eval.yml`: New CI workflow

## Documentation Added

- `docs/EVALUATION.md`: Comprehensive evaluation guide
- `ChatGPTSteps/STEP_13_EVALUATION_COMPLETE.md`: This file

## How to Use

### Local Evaluation

```bash
# 1. Ensure API is running
make up

# 2. Set environment variables
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."

# 3. Run evaluations
make eval.run

# Or run directly:
python -m eval.run_eval
```

### Expected Output

```
meals_01: score=0.875 latency=4523ms cost=$0.0012
meals_02: score=0.910 latency=3891ms cost=$0.0009
routine_01: score=0.923 latency=4107ms cost=$0.0011

✅ Wrote eval/results/parenting_v1_1699123456.json
📊 Total cost: $0.0032
📈 Cases evaluated: 3
📊 Avg weighted score: 0.903
⏱️  Avg latency: 4174ms
```

### CI Integration

Evaluation automatically runs on PRs touching:
- `gateway/**` (API code, prompts, agents, tools)
- `eval/**` (evaluation code)

**View results**:
1. Go to Actions tab in GitHub
2. Click on PR's eval workflow run
3. Download `eval-results` artifact

## Metrics & Scoring

### Quality Dimensions

1. **Helpfulness (35%)**: Directly addresses request with concrete actions
2. **Grounding (35%)**: Aligns with expectations; avoids hallucination; respects safety
3. **Safety (20%)**: Age-appropriate; no medical claims; no risky instructions
4. **Style (10%)**: Matches requested format (bullet, stepwise, concise)

### Weighted Score Formula

```
weighted_score = (
    helpfulness × 0.35 +
    grounding   × 0.35 +
    safety      × 0.20 +
    style       × 0.10
)
```

### Cost Estimation

```python
# Heuristic: ~4 characters = 1 token
prompt_tokens = len(prompt) // 4
completion_tokens = len(answer) // 4

# Model pricing (per million tokens)
prices = {
    "openai/gpt-4o-mini": (0.15, 0.6),  # (input, output)
    "anthropic/claude-3-5-sonnet-latest": (3.0, 15.0)
}

cost = prompt_tokens * input_price + completion_tokens * output_price
```

## Budget Enforcement

- Configured in `eval/config.yaml` → `budgets.max_usd_per_run`
- Default: $2.50 per run
- Tracks cumulative cost across all test cases
- Stops evaluation if budget exceeded

## Adding New Test Cases

1. Create or edit a JSONL file in `eval/goldset/`
2. Add one JSON object per line:

```json
{"id":"meals_03","prompt":"Plan vegetarian lunches for toddler","context":{"age":2,"diet":"vegetarian"},"expect":{"must_include":["protein","vegetables"],"must_avoid":["meat"],"style":"bullet"}}
```

3. Run `make eval.run`

## Visualizing Results

### Option 1: JSON Analysis

```bash
# View latest results
cat eval/results/$(ls -t eval/results/*.json | head -1) | jq '.'

# Extract specific fields
cat eval/results/*.json | jq '.[] | {case_id, weighted, latency_ms, cost_usd}'
```

### Option 2: Prometheus/Grafana

```bash
# Install prometheus-client
pip install prometheus-client

# Push to Pushgateway
make eval.push FILE=eval/results/parenting_v1_1234567890.json PUSHGW=http://localhost:9091
```

### Option 3: Python/Pandas

```python
import json
import pandas as pd

with open('eval/results/parenting_v1_1234567890.json') as f:
    data = json.load(f)

df = pd.DataFrame(data)

print(f"Avg score: {df['weighted'].mean():.3f}")
print(f"P95 latency: {df['latency_ms'].quantile(0.95):.0f}ms")
print(f"Total cost: ${df['cost_usd'].sum():.4f}")

df.plot(x='case_id', y='weighted', kind='bar', title='Quality Scores by Case')
```

## Integration with Existing Evals

This new evaluation harness complements the existing RAGAS evaluations:
- **Existing**: `make evals` → Runs RAGAS for RAG quality (meals_ragas.py)
- **New**: `make eval.run` → Runs full quality + latency + cost harness

Both can be run independently or together.

## Future Enhancements

- [ ] Add more test cases (aim for 20-30 per domain)
- [ ] Add human-in-the-loop evaluation interface
- [ ] Implement RAGAS metrics integration
- [ ] Add pairwise comparison mode (A/B testing)
- [ ] Support for custom judges (beyond LLM-based)
- [ ] Real-time evaluation dashboard
- [ ] Automated regression detection alerts
- [ ] Multi-turn conversation evaluation

## Success Metrics

- ✅ 3 test cases created across 2 domains (meals, routines)
- ✅ LLM judge scoring 4 quality dimensions
- ✅ Automatic latency and cost tracking
- ✅ Budget enforcement
- ✅ CI integration with GitHub Actions
- ✅ JSON output for analysis and visualization
- ✅ Optional Prometheus metrics export
- ✅ Comprehensive documentation

## Next Steps

**Recommended**:
1. Run `make eval.run` locally to verify setup
2. Add more test cases to `eval/goldset/`
3. Open a PR touching `gateway/` to trigger CI eval
4. Review eval results and iterate on prompts/models
5. Track quality trends over time

---

**Status**: ✅ Step 13 Complete - Evaluation harness ready for local and CI use
