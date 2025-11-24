# Step 31 Testing - Quick Start Guide

Choose your testing path:

## 🏃 Fast Path (2 minutes)

Run the integration tests - no dependencies required:

```bash
cd gateway
python test_step31_integration.py
```

**Expected:** ✅ 6/6 tests passed

---

## 🚗 Medium Path (15 minutes)

Run the full evaluation harness with real agents and LLM judging:

```bash
# 1. Set environment variables
export DATABASE_URL="postgresql://user:pass@localhost:5432/dbname"
export OPENAI_API_KEY="sk-..."

# 2. Run evaluation
python run_full_eval.py

# Expected: 8-9/9 cases passed
# Cost: ~$0.02 (using GPT-4o-mini)
```

**See detailed output and JSON results file for debugging**

---

## 🛣️ Full Path (30+ minutes)

Complete end-to-end testing:

### Step 1: Unit Tests
```bash
python test_step31_integration.py
```

### Step 2: Eval Case Validation
```bash
python gateway/eval/run_personalization_eval.py
```

### Step 3: Full Eval Harness
```bash
export DATABASE_URL="..."
export OPENAI_API_KEY="..."
python run_full_eval.py
```

### Step 4: Manual API Testing
```bash
# See STEP_31_QUICK_TEST.md for curl commands
curl -X PATCH /v1/memory/profile -d '{"preferences":{"diet":{"allergies":["peanuts"]}}}'
curl -X POST /v1/assist/stream -d '{"goal":"dinner ideas","mode":"meals"}'
# Verify: NO peanuts in response
```

### Step 5: Database Verification
```sql
-- Check normalized profile structure
SELECT preferences->'diet' FROM user_profiles WHERE user_id = 9999;

-- Check memory writeback
SELECT key, value FROM user_memories WHERE key LIKE 'meals/%';
```

---

## 📝 What Each Test Validates

### `test_step31_integration.py`
- ✅ Profile normalization logic
- ✅ Memory filtering by domain
- ✅ Data extraction from profiles
- ✅ Data extraction from memories
- ✅ Memory writeback structure

### `run_personalization_eval.py`
- ✅ Test case JSON structure
- ✅ All required fields present
- ✅ Profile and memory schemas valid

### `run_full_eval.py`
- ✅ Real agent execution
- ✅ Actual database operations
- ✅ Personalization in agent outputs
- ✅ LLM judging of quality
- ✅ Critical safety checks (allergens)

---

## 🎯 Success Criteria

### Minimum (Fast Path)
- All 6 integration tests pass ✅

### Good (Medium Path)
- Integration tests pass ✅
- 7+ eval cases pass (78%+)
- No critical allergen violations

### Excellent (Full Path)
- All tests pass ✅
- 8-9 eval cases pass (89%+)
- Safety score = 1.0 for allergy cases
- Manual API tests confirm behavior
- Database verification shows correct structure

---

## 🚨 If Tests Fail

### Integration Tests Fail
→ Code logic error - check implementation in modified files

### Eval Harness Fails
→ Check which cases failed and why:
```bash
# Results saved to eval_results_TIMESTAMP.json
cat eval_results_*.json | jq '.[] | select(.status=="fail")'
```

### Common Issues:

**"Database connection failed"**
```bash
# Check DATABASE_URL
echo $DATABASE_URL
# Should be: postgresql://...
```

**"Import error"**
```bash
# Install dependencies
pip install sqlalchemy psycopg openai anthropic
```

**"Allergens in output" (CRITICAL)**
- Check meal_agent.py prompts
- Verify profile normalization
- Ensure allergies extracted correctly

**"Routine past bedtime"**
- Check routine_agent.py prompts
- Verify bedtime extraction
- Ensure time calculations correct

---

## 📚 Full Documentation

| Quick Reference | Comprehensive Guide |
|----------------|---------------------|
| This file (quickstart) | `STEP_31_TESTING_GUIDE.md` |
| `STEP_31_QUICK_TEST.md` | `STEP_31_IMPLEMENTATION_SUMMARY.md` |
| | `EVAL_HARNESS_README.md` |

---

## ✅ Ready to Deploy?

Before deploying, make sure:

- [ ] Fast path tests pass (2 min)
- [ ] Medium path tests pass (15 min)
- [ ] Manual smoke test on staging
- [ ] Database schema up to date
- [ ] Monitoring in place

**Start with:** `python test_step31_integration.py`
