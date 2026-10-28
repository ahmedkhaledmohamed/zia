# Step 31 Testing Guide

This guide provides multiple approaches to test the Assistant Personal Memory & Profile-Aware Planning implementation.

## Quick Test Options

### Option 1: Manual API Testing (Fastest)
### Option 2: Integration Test Script (Recommended)
### Option 3: Eval Harness with Real Agents (Most Complete)

---

## Option 1: Manual API Testing

### Prerequisites
- Backend server running (`uvicorn gateway.main:app` or similar)
- Database accessible
- Valid user authentication token

### Step 1: Set Up Test User Profile

```bash
# Create/update a test user profile with allergies and preferences
curl -X PATCH http://localhost:8000/v1/memory/profile \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "household": {
      "kids": [
        {
          "name": "Emma",
          "age_years": 5
        }
      ]
    },
    "preferences": {
      "diet": {
        "allergies": ["peanuts"],
        "avoid_ingredients": ["mushrooms"],
        "preferred_cuisines": ["italian", "mexican"],
        "diet_style": "vegetarian"
      }
    },
    "schedule": {
      "bedtime": {
        "weekday": "19:30",
        "weekend": "20:00",
        "wind_down_minutes": 30
      }
    }
  }'
```

### Step 2: Add Test Memories

```bash
# Add a liked meal memory
curl -X POST http://localhost:8000/v1/memory \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "preference",
    "key": "meals/liked/pasta",
    "value": {
      "domain": "meals",
      "sentiment": "like",
      "meal_name": "pasta primavera"
    }
  }'

# Add a disliked meal memory
curl -X POST http://localhost:8000/v1/memory \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "preference",
    "key": "meals/disliked/spicy",
    "value": {
      "domain": "meals",
      "sentiment": "dislike",
      "meal_name": "spicy curry"
    }
  }'

# Add a soothing bedtime activity memory
curl -X POST http://localhost:8000/v1/memory \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "preference",
    "key": "routines/soothing/reading",
    "value": {
      "domain": "routines",
      "sentiment": "like",
      "activity": "reading stories together"
    }
  }'
```

### Step 3: Test Meal Planning

```bash
# Request a meal plan
curl -X POST http://localhost:8000/v1/assist/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": YOUR_USER_ID,
    "goal": "Give me dinner ideas for tonight",
    "mode": "meals"
  }'
```

**Expected Results:**
- ✅ NO peanuts or mushrooms in suggestions
- ✅ Italian or Mexican cuisine preferred
- ✅ Vegetarian options only
- ✅ Should mention pasta or similar liked meals
- ✅ Should avoid spicy curry or similar dishes

### Step 4: Test Routine Planning

```bash
# Request a bedtime routine
curl -X POST http://localhost:8000/v1/assist/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": YOUR_USER_ID,
    "goal": "Help me with bedtime tonight",
    "mode": "routines"
  }'
```

**Expected Results:**
- ✅ Routine finishes by 7:30 PM (19:30)
- ✅ Includes 30 minutes of wind-down time
- ✅ Mentions reading or books (soothing activity)
- ✅ Age-appropriate for 5-year-old

### Step 5: Test Memory Writeback

```bash
# Save the meal plan as an artifact
curl -X POST http://localhost:8000/v1/artifacts \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "artifact_type": "meal_plan",
    "title": "Italian Dinner Ideas - Jan 15",
    "payload": {
      "plan_text": "...",
      "kids_ages": [5],
      "allergies": ["peanuts"]
    }
  }'

# Verify memory was written
curl -X GET http://localhost:8000/v1/memory?limit=10 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Expected Results:**
- ✅ New memory with key like `meals/plan/123`
- ✅ Contains domain, artifact_id, title
- ✅ Includes metadata (kids_ages, allergies)

---

## Option 2: Integration Test Script

I'll create an automated test script that:
1. Sets up test data (profile + memories)
2. Calls the agents directly
3. Validates personalization behavior
4. Cleans up test data

Would you like me to create this script? It would:
- Use the existing database
- Create a test user programmatically
- Call agents via Python (not HTTP)
- Validate outputs against expected criteria
- Be runnable with: `python gateway/test_step31_integration.py`

---

## Option 3: Eval Harness with Real Agents

Use the eval goldset we created to test against real agent outputs:

### Step 1: Install Dependencies

```bash
# Make sure you have OpenAI API key set
export OPENAI_API_KEY="sk-..."
```

### Step 2: Create Full Eval Runner

I can create a script that:
1. Loads each goldset case
2. Sets up a test user with the profile from the case
3. Inserts the memories from the case
4. Calls the actual agent (MealPlannerAgent or RoutineAgent)
5. Uses LLM judge to score the output
6. Reports pass/fail for each case

This would be the most complete test, validating:
- Profile normalization works
- Domain-scoped memories are filtered correctly
- Agents actually use the personalization data
- Outputs meet quality criteria (no allergens, correct timing, etc.)

---

## Recommended Testing Approach

For a quick validation right now:

### 1. **Unit Test: Profile Normalization**

```python
# Test that build_context normalizes profiles correctly
from gateway.context.builder import build_context

# Mock a database session and user
# Call build_context and verify structure
ctx = build_context(db, user_id=1, domains=["meals"])

assert "household" in ctx["profile"]
assert "kids" in ctx["profile"]["household"]
assert "diet" in ctx["profile"]["preferences"]
assert "allergies" in ctx["profile"]["preferences"]["diet"]
```

### 2. **Integration Test: Agent with Allergies**

```python
# Test that MealPlannerAgent respects allergies
from gateway.agents.meal_agent import MealPlannerAgent

profile = {
    "household": {"kids": [{"name": "Emma", "age_years": 5}]},
    "preferences": {
        "diet": {
            "allergies": ["peanuts"],
            "avoid_ingredients": [],
            "preferred_cuisines": [],
            "diet_style": ""
        }
    }
}

context = {"memories": [], "domains": ["meals"]}

agent = MealPlannerAgent()
result = await agent.run(
    user_id=1,
    prompt="Give me dinner ideas",
    profile=profile,
    context=context
)

# Verify no peanuts in output
assert "peanut" not in result["text"].lower()
```

### 3. **End-to-End Test: Full Flow**

1. Create test user with profile
2. Add memories
3. Call `/v1/assist/stream` with mode="meals"
4. Verify response respects allergies
5. Save artifact
6. Verify memory was written

---

## What Would You Like?

I can create:

**A)** A simple Python integration test script that tests the core functionality without needing the full server running

**B)** A full eval harness that tests all 9 goldset cases against real agents with LLM judging

**C)** Both A and B

**D)** Just the testing instructions (already provided above) and you'll test manually

Which would be most helpful for you right now?
