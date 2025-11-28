# Bug Fix: Chores Mode Routing Issue

## Issue
When calling `/v1/assist/stream` with `mode="chores"`, requests were incorrectly routing to the MealPlannerAgent instead of ChoresAgent, resulting in meal plans being generated instead of chore schedules.

## Root Cause
The `mode` parameter from the request was not being added to the context dictionary before intent classification. 

In `gateway/routes/assist.py`, the `build_context()` function was called but the `inp.mode` value was never added to the returned context.

When `classify_intent()` checked for `context["mode"]` on line 28-35 of `intent.py`, it would find nothing and fall back to keyword matching, which could misclassify chore requests.

## Fix
**File**: `gateway/routes/assist.py` (line 77-79)

Added explicit mode to context after building it:

```python
context = build_context(db=db, user_id=inp.user_id, domains=domains)
# Add mode to context for intent classification
if inp.mode:
    context["mode"] = inp.mode
```

This ensures that when `classify_intent()` is called in the orchestrator, it can properly read the explicit mode and route to the correct agent.

## Code Flow

### Before Fix:
1. Request: `{"mode": "chores", "goal": "Create weekly chores"}`
2. `build_context()` called with `domains=["chores"]`
3. Context returned WITHOUT `mode` key
4. `classify_intent(prompt, context)` called
5. `context.get("mode")` returns None
6. Falls back to keyword matching
7. Keyword "weekly" or similar triggers `meal_planning` 🐛

### After Fix:
1. Request: `{"mode": "chores", "goal": "Create weekly chores"}`
2. `build_context()` called with `domains=["chores"]`
3. **`context["mode"] = "chores"` explicitly set**
4. `classify_intent(prompt, context)` called
5. `context.get("mode")` returns `"chores"`
6. Returns `"chores"` immediately (line 34) ✅
7. Routes to ChoresAgent correctly

## Testing
After deploying the fix:

```bash
curl -X POST localhost:8000/v1/assist/stream \
  -H "content-type: application/json" \
  -d '{"user_id":1,"goal":"Create weekly chores","mode":"chores"}'
```

Should now correctly:
- Route to ChoresAgent
- Generate chore schedules
- Return `chore_schedule` artifacts

## Files Changed
- `gateway/gateway/routes/assist.py` - Added mode to context

## Commit
```
c9b60a9 - fix: Pass mode to context for proper intent classification
```

## Impact
- ✅ Chores mode now routes correctly to ChoresAgent
- ✅ Routines mode already worked (same fix applies)
- ✅ Meals mode already worked (same fix applies)
- ✅ No breaking changes to existing functionality
- ✅ Fallback to keyword matching still works if mode not specified
