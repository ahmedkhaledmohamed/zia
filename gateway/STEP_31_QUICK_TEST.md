# Step 31 - Quick Testing Reference

## ✅ Tests Completed

### Automated Integration Tests
```bash
python test_step31_integration.py
```

**Results:** All 6 tests passed ✓
- Profile normalization
- Domain-scoped memory filtering
- Allergy extraction from profile
- Preference extraction from memories
- Bedtime schedule extraction
- Memory writeback structure

### Eval Case Validation
```bash
python gateway/eval/run_personalization_eval.py
```

**Results:** All 9 goldset cases validated ✓
- 4 meal personalization cases
- 5 routine personalization cases

### Syntax Validation
All 7 modified Python files have valid syntax ✓

---

## 🚀 Next Testing Steps

### 1. Manual API Testing (Quick Smoke Test)

If you have the backend running, you can quickly verify the implementation:

```bash
# Set your auth token
export TOKEN="your-bearer-token"
export API_URL="http://localhost:8000"

# 1. Update user profile with allergies
curl -X PATCH $API_URL/v1/memory/profile \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "household": {
      "kids": [{"name": "Test Kid", "age_years": 5}]
    },
    "preferences": {
      "diet": {
        "allergies": ["peanuts"],
        "preferred_cuisines": ["italian"]
      }
    }
  }'

# 2. Request a meal plan
curl -X POST $API_URL/v1/assist/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": YOUR_USER_ID,
    "goal": "Give me dinner ideas",
    "mode": "meals"
  }'

# Expected: NO peanuts in response, Italian cuisine preferred
```

### 2. Database Verification

Check that the canonical structure is being used:

```sql
-- Check a user profile
SELECT household, preferences, schedule
FROM user_profiles
WHERE user_id = YOUR_TEST_USER_ID;

-- Check memories with domain prefixes
SELECT key, value
FROM user_memories
WHERE user_id = YOUR_TEST_USER_ID
  AND key LIKE 'meals/%';
```

### 3. Full End-to-End Test

**Scenario:** User with peanut allergy gets personalized meal suggestions

1. **Setup profile** (via API or directly in DB)
2. **Add liked meal memory** (`meals/liked/pasta`)
3. **Request meal plan** via `/v1/assist/stream?mode=meals`
4. **Verify output:**
   - No peanuts mentioned ✓
   - Pasta or similar liked meals suggested ✓
5. **Save meal plan** as artifact
6. **Check memory table:** New `meals/plan/{id}` memory exists ✓

**Scenario:** Child with 7:30 PM bedtime gets routine

1. **Setup profile** with `schedule.bedtime.weekday = "19:30"`
2. **Add soothing activity** (`routines/soothing/reading`)
3. **Request routine** via `/v1/assist/stream?mode=routines`
4. **Verify output:**
   - Routine finishes by 7:30 PM ✓
   - Includes reading/books ✓
   - Age-appropriate for child ✓

---

## 🔍 What to Look For

### ✅ Success Indicators

**For Meals:**
- Agent output contains NO allergens
- Preferred cuisines appear in suggestions
- Avoided ingredients are not mentioned
- Liked meals from memory are referenced
- Disliked meals are avoided

**For Routines:**
- Routine timeline finishes by bedtime
- Wind-down time matches schedule
- Soothing activities from memory are included
- Trigger activities are avoided
- Age-appropriate for all children

**For Memory Writeback:**
- New memories created when artifacts saved
- Keys follow `domain/plan/{id}` pattern
- Values include domain, artifact_id, metadata

### ❌ Failure Indicators

- Allergens appear in meal suggestions (CRITICAL)
- Routines end significantly past bedtime
- Preferences from profile/memories ignored
- No memories written when artifacts saved
- Errors in profile normalization

---

## 🧪 Advanced Testing (Optional)

### Full Eval Harness with LLM Judging

To test with actual LLM judging of outputs:

1. **Install dependencies:**
   ```bash
   pip install openai  # If not already installed
   export OPENAI_API_KEY="sk-..."
   ```

2. **Create full eval runner** that:
   - Loads each goldset case
   - Sets up test user with profile
   - Calls actual agents
   - Uses LLM judge to score outputs
   - Reports pass/fail with scores

3. **Run:** (script to be created if needed)
   ```bash
   python gateway/eval/run_full_personalization_eval.py
   ```

Would you like me to create this full eval harness script?

---

## 📊 Test Coverage Summary

| Component | Test Type | Status |
|-----------|-----------|--------|
| Profile normalization | Unit | ✅ Pass |
| Domain-scoped memories | Unit | ✅ Pass |
| Allergy extraction | Unit | ✅ Pass |
| Memory extraction | Unit | ✅ Pass |
| Bedtime extraction | Unit | ✅ Pass |
| Memory writeback | Unit | ✅ Pass |
| Eval case structure | Validation | ✅ Pass (9/9) |
| Syntax validation | Linting | ✅ Pass (7/7 files) |
| Live API testing | Manual | ⏳ Pending |
| Full agent execution | Integration | ⏳ Pending |
| LLM judge scoring | End-to-end | ⏳ Pending |

---

## 🎯 Recommended Next Action

**Option A - Quick Verification (5 minutes):**
Run the manual API test above if backend is running

**Option B - Thorough Validation (30 minutes):**
1. Deploy to staging
2. Create test user with profile
3. Test both meal and routine flows
4. Verify memory writeback in database

**Option C - Full Quality Assurance (2 hours):**
Create and run full eval harness with LLM judging of all 9 goldset cases against real agent outputs

Which would you like to pursue?
