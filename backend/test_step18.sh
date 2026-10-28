#!/bin/bash
# Test script for Step 18: Agent Orchestrator

set -e

PRODUCTION_URL="https://parenting-assistant-platform-39b47.ondigitalocean.app"

echo "🧪 Testing Step 18: Agent Orchestrator"
echo "======================================"
echo ""

# Test 1: Meal Planning Request (should route to MealPlannerAgent)
echo "Test 1: Meal Planning Request"
echo "------------------------------"
echo "Prompt: 'Plan dinners for next week, kid-friendly, no nuts'"
echo "Expected intent: meal_planning"
echo "Expected agent: meal_planner"
echo ""
curl -s -X POST "$PRODUCTION_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 999, "goal": "Plan dinners for next week, kid-friendly, no nuts", "mode": "meals"}' \
  | head -30
echo ""
echo ""

# Test 2: Routine Request (should route to RoutineAgent)
echo "Test 2: Routine Request"
echo "-----------------------"
echo "Prompt: 'Create a bedtime routine for my 4-year-old'"
echo "Expected intent: routines"
echo "Expected agent: routine_planner"
echo ""
curl -s -X POST "$PRODUCTION_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 999, "goal": "Create a bedtime routine for my 4-year-old", "mode": "routines"}' \
  | head -30
echo ""
echo ""

# Test 3: Generic Parenting Question (should route to GenericParentingAgent)
echo "Test 3: Generic Parenting Question"
echo "-----------------------------------"
echo "Prompt: 'How do I deal with picky eating?'"
echo "Expected intent: generic"
echo "Expected agent: generic_parenting"
echo ""
curl -s -X POST "$PRODUCTION_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 999, "goal": "How do I deal with picky eating?"}' \
  | head -30
echo ""
echo ""

echo "✅ All tests completed!"
echo ""
echo "To verify:"
echo "  - Check that each response contains 'meta' with 'intent' and 'agent' fields"
echo "  - Verify intent classification is correct"
echo "  - Verify the final response is relevant to the prompt"
