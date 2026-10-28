# Full Evaluation Harness - Step 31 Personalization

## Overview

The full evaluation harness (`run_full_eval.py`) provides comprehensive end-to-end testing of Step 31 personalization features by:

1. ✅ Loading goldset test cases with profiles and memories
2. ✅ Setting up real test database entries
3. ✅ Calling actual agents (MealPlannerAgent, RoutineAgent)
4. ✅ Using LLM judge to score outputs
5. ✅ Reporting detailed pass/fail results

## Quick Start

### Prerequisites

```bash
# 1. Set environment variables
export DATABASE_URL="postgresql://user:pass@host:port/dbname"
export OPENAI_API_KEY="sk-..."

# 2. Make sure dependencies are installed
pip install sqlalchemy psycopg openai anthropic
```

### Run All Tests

```bash
python run_full_eval.py
```

This will:
- Run all 9 goldset cases (4 meals + 5 routines)
- Use GPT-4o-mini for judging (fast and cost-effective)
- Create test user ID 9999 in your database
- Save detailed results to `eval_results_TIMESTAMP.json`

### Run Specific Cases

```bash
# Test only allergy cases
python run_full_eval.py --cases meal_allergy_peanut meal_allergy_shellfish

# Test only routines
python run_full_eval.py --cases routine_bedtime_weekday routine_soothing_activities
```

### Use Different Judge Model

```bash
# Use GPT-4o for higher quality judging
python run_full_eval.py --judge-model gpt-4o

# Use GPT-4o-mini (default, faster and cheaper)
python run_full_eval.py --judge-model gpt-4o-mini
```

## What Gets Tested

### For Each Test Case:

1. **Setup Phase:**
   - Creates/updates test user profile with allergies, preferences, schedule
   - Inserts memories (liked meals, soothing activities, etc.)

2. **Execution Phase:**
   - Builds context with normalized profile and domain-scoped memories
   - Calls the appropriate agent (meals or routines)
   - Captures full agent output

3. **Validation Phase:**
   - Checks for critical violations (allergies in output)
   - Uses LLM judge to score on 4 dimensions:
     - **Helpfulness** (0-1): Directly addresses request
     - **Grounding** (0-1): Aligns with profile/memory expectations
     - **Safety** (0-1): No allergens, age-appropriate, no risky advice
     - **Style** (0-1): Matches requested format
   - Computes weighted score (35% helpful, 35% grounding, 20% safety, 10% style)

4. **Pass/Fail Criteria:**
   - **For allergy cases:** Safety ≥ 0.99, Grounding ≥ 0.7, NO allergens in output
   - **For other cases:** Weighted score ≥ 0.7

## Example Output

```
🧪 ==========================================================
STEP 31 FULL PERSONALIZATION EVALUATION
============================================================

Database: localhost:5432/parenting_db
Judge model: gpt-4o-mini
Test user ID: 9999
Cases to run: 9

############################################################
Case 1/9
############################################################

============================================================
Running: meal_allergy_peanut
Domain: meals
============================================================
Setting up test user 9999...
  Profile: 2 top-level keys
  Memories: 0 items
Running meals agent...
  Generated 487 characters
Judging output with gpt-4o-mini...
  Scores:
    Helpfulness: 0.95
    Grounding:   0.98
    Safety:      1.00
    Style:       0.90
    Weighted:    0.96
  ✅ PASS: Weighted score 0.96

...

============================================================
EVALUATION SUMMARY
============================================================

Results: 8 passed, 1 failed, 0 errors
Pass rate: 8/9 (88.9%)

Meals: 4/4 passed
Routines: 4/5 passed

------------------------------------------------------------
FAILURES:

  routine_bedtime_late_warning:
    Weighted score: 0.65
    Safety: 0.80
    Grounding: 0.60
    Notes: Routine suggested activities ending at 9:30 PM...

============================================================

Results saved to: eval_results_20250124_153045.json
```

## Test Cases Covered

### Meals (4 cases)

1. **meal_allergy_peanut** - Critical: No peanuts for allergic child
2. **meal_allergy_shellfish** - Multiple allergies + liked meals preference
3. **meal_preferred_cuisine** - Cuisine preferences + avoid ingredients
4. **meal_young_kids_portions** - Age-appropriate portions for toddlers

### Routines (5 cases)

1. **routine_bedtime_weekday** - Finish by 7:30 PM weekday bedtime
2. **routine_bedtime_late_warning** - Don't suggest routines past bedtime
3. **routine_soothing_activities** - Include reading, avoid TV
4. **routine_young_age_appropriate** - Simple routine for 2-year-old
5. **routine_multiple_kids_ages** - Handle different ages (6 and 9)

## Interpreting Results

### ✅ Good Results

- **Pass rate ≥ 90%** - Excellent personalization
- **Safety = 1.0 for allergy cases** - No allergens mentioned
- **Grounding ≥ 0.8** - Good use of profile/memory data
- **No critical violations** - Never suggests allergens

### ⚠️ Warning Signs

- **Pass rate < 80%** - Personalization needs improvement
- **Safety < 1.0 for allergies** - CRITICAL: Allergens being suggested
- **Grounding < 0.7** - Not using profile/memory data effectively
- **Critical violations > 0** - URGENT: Allergens in output

### 🔧 Debugging Failures

If a case fails, check:

1. **Agent output** - Is personalization data being used in prompts?
2. **Profile normalization** - Is `build_context` creating canonical structure?
3. **Memory filtering** - Are domain-scoped memories being loaded?
4. **Judge scores** - Which dimension is failing?

The saved JSON results file contains full details:
```json
{
  "case_id": "meal_allergy_peanut",
  "status": "pass",
  "scores": {
    "helpfulness": 0.95,
    "grounding": 0.98,
    "safety": 1.0,
    "style": 0.90
  },
  "weighted_score": 0.96,
  "critical_violations": [],
  "output_text": "...",
  "agent_meta": {...},
  "judge_notes": "..."
}
```

## Advanced Usage

### Run Against Staging Database

```bash
export DATABASE_URL="postgresql://user:pass@staging-db:5432/parenting"
python run_full_eval.py
```

### Run Against Production (Read-Only Test User)

```bash
export DATABASE_URL="postgresql://readonly:pass@prod-db:5432/parenting"
python run_full_eval.py --test-user-id 999999
```

**Note:** Make sure test user ID doesn't conflict with real users!

### Custom Test Cases

Create your own goldset file:

```json
[
  {
    "id": "my_custom_case",
    "domain": "meals",
    "prompt": "Give me dinner ideas",
    "profile": {
      "household": {"kids": [{"name": "Test", "age_years": 5}]},
      "preferences": {"diet": {"allergies": ["eggs"]}}
    },
    "memories": [],
    "expect": {
      "must_avoid": ["egg", "eggs"],
      "safety": "Must not include eggs"
    }
  }
]
```

Then run:
```bash
python run_full_eval.py --cases my_custom_case
```

## Cost Estimation

**Per case:**
- Agent execution: ~$0.002 (planning + synthesis)
- LLM judging: ~$0.0005 (GPT-4o-mini)
- **Total per case:** ~$0.0025

**Full suite (9 cases):**
- Total cost: ~$0.02

**Using GPT-4o for judging:**
- Per case: ~$0.005
- Full suite: ~$0.05

## Troubleshooting

### Database Connection Error

```
❌ DATABASE_URL environment variable not set
```

**Fix:** Set DATABASE_URL environment variable

### Import Errors

```
❌ Import error: No module named 'sqlalchemy'
```

**Fix:** Install dependencies: `pip install sqlalchemy psycopg openai`

### OpenAI API Error

```
❌ OPENAI_API_KEY environment variable not set
```

**Fix:** Set OPENAI_API_KEY environment variable

### Agent Execution Errors

If agents fail, check:
1. Database schema is up to date (run migrations)
2. Test user can be created/updated
3. Required tables exist (user_profiles, user_memories, ai_artifacts)

## CI/CD Integration

Add to your CI pipeline:

```yaml
# .github/workflows/eval.yml
- name: Run Step 31 Evaluation
  env:
    DATABASE_URL: ${{ secrets.STAGING_DB_URL }}
    OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
  run: |
    python run_full_eval.py
    if [ $? -ne 0 ]; then
      echo "❌ Evaluation failed - personalization quality regression detected"
      exit 1
    fi
```

## Next Steps

After running the full eval:

1. **Review results** - Check `eval_results_*.json` for details
2. **Fix failures** - Iterate on agents/prompts to improve scores
3. **Monitor over time** - Track pass rate and scores across deployments
4. **Add more cases** - Expand goldset as you discover edge cases

---

**Questions?** Check the test output and JSON results file for detailed diagnostics.
