# Benchmarks & Performance Tracking

This directory tracks historical performance metrics and quality benchmarks for the Parenting Assistant platform.

## Purpose

Track key metrics over time to:
- 📊 Monitor performance trends
- 🔍 Detect regressions early
- 📈 Measure improvements
- 🎯 Set quality baselines

## What We Track

### Included (✅ Commit to Git)
- **Summary metrics**: Latency, quality scores, cost estimates
- **Aggregated data**: Averages, P95, success rates
- **Benchmark snapshots**: Periodic baseline measurements
- **Model configurations**: Which models were tested

### Excluded (❌ Gitignored)
- Raw evaluation outputs (`eval/results/*.json`)
- Full API responses
- Potentially sensitive data

## File Naming Convention

```
YYYY-MM-DD-{environment}-{description}.json
```

Examples:
- `2025-11-06-production-baseline.json` - Initial production baseline
- `2025-11-10-production-post-optimization.json` - After optimization work
- `2025-11-15-staging-model-comparison.json` - Comparing different models

## Benchmark Schema

```json
{
  "date": "YYYY-MM-DD",
  "environment": "production|staging|local",
  "deployment": "digitalocean-app-platform|local|ci",
  "version": "step-X-description",
  "rag_status": {
    "embeddings_count": 39,
    "recipes": 5,
    "knowledge_chunks": 34
  },
  "models": {
    "planning": "model-name",
    "synthesis": "model-name",
    "embedding": "model-name"
  },
  "test_cases": [
    {
      "id": "unique-test-id",
      "description": "What this test does",
      "mode": "meals|chores|routines",
      "metrics": {
        "latency_ms": 13067,
        "quality_score": 0.92,
        "cost_usd": 0.0015
      }
    }
  ],
  "summary": {
    "avg_latency_ms": 11572,
    "p95_latency_ms": 13067,
    "avg_quality_score": 0.92,
    "total_cost_usd": 0.0030,
    "status": "healthy|degraded|critical"
  },
  "notes": [
    "Context about this benchmark run",
    "Any significant changes or observations"
  ]
}
```

## How to Create a Benchmark

### Option 1: Manual Snapshot (Quick)

Create a JSON file with summary metrics from recent testing:

```bash
cat > benchmarks/$(date +%Y-%m-%d)-production-check.json <<'EOF'
{
  "date": "2025-11-06",
  "environment": "production",
  "summary": {
    "avg_latency_ms": 12000,
    "status": "healthy"
  }
}
EOF
```

### Option 2: From Evaluation Results (Automated)

Run evaluations and extract summary:

```bash
# Run evals (creates eval/results/*.json)
make eval.run

# Extract summary into benchmark (TODO: create helper script)
python scripts/extract_benchmark.py eval/results/latest.json > benchmarks/$(date +%Y-%m-%d)-eval.json
```

### Option 3: Production Spot Check

Quick production test and manual recording:

```bash
# Test production
curl -X POST https://your-api.com/v1/assist/stream \
  -H 'Content-Type: application/json' \
  -d '{"user_id":999,"goal":"test","mode":"meals"}' \
  | grep elapsed_ms

# Record result in benchmarks/YYYY-MM-DD-production-spot.json
```

### Option 4: Automated CI Workflow (Recommended)

Run the evaluation workflow manually from GitHub Actions to automatically create benchmarks:

**Steps:**
1. Go to **Actions** → **Eval (cheap)** in GitHub
2. Click **Run workflow**
3. Configure inputs:
   - **Environment**: URL to test (default: `http://127.0.0.1:8000` for CI, or use production URL)
   - **Create benchmark**: `true` to save benchmark snapshot
4. Click **Run workflow**

**What it does:**
- ✅ Runs full evaluation suite against specified environment
- 📊 Compares results against latest production baseline
- 📈 Shows regression detection (latency/quality changes)
- 💾 Creates benchmark snapshot in `benchmarks/YYYY-MM-DD-ci-{sha}.json`
- 📦 Uploads artifacts for review

**Comparison Output Example:**
```
============================================================
📊 BENCHMARK COMPARISON
============================================================
Metric                         Current      Baseline     Change
------------------------------------------------------------
Avg Latency (ms)               11200        11572        -3.2%
P95 Latency (ms)               12500        13067
Quality Score                  0.94         0.92         +0.02
Test Cases                     2
============================================================
✅ PASSED - Metrics within acceptable thresholds
```

**Thresholds:**
- Latency regression: >15% increase → ⚠️ Warning
- Quality drop: >0.10 decrease → ⚠️ Warning

**Cost:** ~$0.10-0.25 per run (OpenAI API usage for LLM judge)

## When to Create Benchmarks

### Required
- ✅ **Before/after major changes**: Model updates, prompt changes, infrastructure changes
- ✅ **Release milestones**: End of each step, before production deploy
- ✅ **Performance issues**: When investigating slowdowns or quality drops

### Optional
- Weekly production spot checks
- After adding new features
- When comparing different models

## Analyzing Trends

### View Latest Metrics

```bash
# Show latest benchmark
cat benchmarks/$(ls -t benchmarks/*.json | head -1) | jq '.summary'
```

### Compare Over Time

```bash
# Compare latency trend
for f in benchmarks/*.json; do
  echo -n "$(basename $f): "
  jq -r '.summary.avg_latency_ms' $f
done
```

### Visualize (Python/Pandas)

```python
import json, glob, pandas as pd

files = sorted(glob.glob('benchmarks/*.json'))
data = []
for f in files:
    with open(f) as fp:
        b = json.load(fp)
        data.append({
            'date': b['date'],
            'latency': b['summary']['avg_latency_ms'],
            'quality': b['summary'].get('avg_quality_score', None)
        })

df = pd.DataFrame(data)
df.plot(x='date', y=['latency', 'quality'], subplots=True)
```

## Quality Thresholds

### Latency
- ✅ **Good**: < 10 seconds
- ⚠️ **Warning**: 10-15 seconds
- ❌ **Critical**: > 15 seconds

### Quality Score (LLM Judge)
- ✅ **Good**: > 0.85
- ⚠️ **Warning**: 0.70-0.85
- ❌ **Critical**: < 0.70

### RAG Retrieval
- ✅ **Good**: > 3 recipes found
- ⚠️ **Warning**: 1-3 recipes
- ❌ **Critical**: 0 recipes (RAG not working)

## Example Workflow

1. **Before deploying a change:**
   ```bash
   # Create baseline
   # ... test production
   # Save metrics to benchmarks/YYYY-MM-DD-pre-change.json
   ```

2. **After deploying:**
   ```bash
   # Test again
   # Save metrics to benchmarks/YYYY-MM-DD-post-change.json
   ```

3. **Compare:**
   ```bash
   diff benchmarks/*pre-change.json benchmarks/*post-change.json
   ```

4. **Commit if metrics are good:**
   ```bash
   git add benchmarks/
   git commit -m "docs: Add benchmark after optimization - latency improved 20%"
   ```

## Tips

- 📝 **Add context in notes**: Explain what changed, why it matters
- 🎯 **Focus on trends**: Single data points are less useful than trends
- ⚡ **Keep it lightweight**: Don't store full responses, just metrics
- 🔄 **Update regularly**: Weekly or after significant changes
- 📊 **Visualize**: Use charts to spot trends quickly

---

**Last Updated**: 2025-11-06 (Step 13 - Evaluation Harness Complete)
