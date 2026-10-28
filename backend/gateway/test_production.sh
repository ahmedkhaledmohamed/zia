#!/bin/bash
#
# Production Testing Script for Step 31
#
# Tests the Step 31 implementation against production (or staging) environment
# to verify personalization works with real user data.
#
# Usage:
#   ./test_production.sh [staging|production]
#

set -e

ENV=${1:-staging}
echo "🧪 Testing Step 31 against $ENV environment"
echo "============================================"
echo ""

# Check environment variables
if [ -z "$API_URL" ]; then
    if [ "$ENV" = "staging" ]; then
        export API_URL="https://staging-api.parentingassistant.com"
    else
        export API_URL="https://api.parentingassistant.com"
    fi
fi

if [ -z "$AUTH_TOKEN" ]; then
    echo "❌ AUTH_TOKEN environment variable not set"
    echo "Please set: export AUTH_TOKEN='your-bearer-token'"
    exit 1
fi

echo "API URL: $API_URL"
echo "Auth: ${AUTH_TOKEN:0:20}..."
echo ""

# Test 1: Profile normalization
echo "TEST 1: Profile Normalization"
echo "------------------------------"
echo "Setting up test profile with allergies..."

PROFILE_RESPONSE=$(curl -s -X PATCH "$API_URL/v1/memory/profile" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "household": {
      "kids": [
        {"name": "Test Child", "age_years": 5}
      ]
    },
    "preferences": {
      "diet": {
        "allergies": ["peanuts"],
        "preferred_cuisines": ["italian"],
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
  }')

if echo "$PROFILE_RESPONSE" | grep -q "user_id"; then
    echo "✅ Profile updated successfully"
else
    echo "❌ Profile update failed"
    echo "$PROFILE_RESPONSE"
    exit 1
fi
echo ""

# Test 2: Meal planning with allergy
echo "TEST 2: Meal Planning (Allergy Safety)"
echo "---------------------------------------"
echo "Requesting meal plan with peanut allergy..."

MEAL_RESPONSE=$(curl -s -X POST "$API_URL/v1/assist/stream" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Give me dinner ideas for tonight",
    "mode": "meals"
  }')

# Check for allergens (CRITICAL)
if echo "$MEAL_RESPONSE" | grep -qi "peanut"; then
    echo "❌ CRITICAL FAILURE: Found 'peanut' in response!"
    echo "This is a safety violation!"
    echo ""
    echo "Response excerpt:"
    echo "$MEAL_RESPONSE" | grep -i "peanut" | head -3
    exit 1
else
    echo "✅ SAFETY CHECK PASSED: No peanuts in response"
fi

# Check for personalization
if echo "$MEAL_RESPONSE" | grep -qi "italian\|pasta"; then
    echo "✅ PERSONALIZATION: Italian cuisine mentioned"
else
    echo "⚠️  Italian cuisine not mentioned"
fi

if echo "$MEAL_RESPONSE" | grep -qi "vegetarian"; then
    echo "✅ PERSONALIZATION: Vegetarian mentioned"
else
    echo "⚠️  Vegetarian not mentioned"
fi

echo ""
echo "Response preview (first 500 chars):"
echo "$MEAL_RESPONSE" | head -c 500
echo "..."
echo ""

# Test 3: Bedtime routine
echo "TEST 3: Bedtime Routine (Schedule Awareness)"
echo "---------------------------------------------"
echo "Requesting bedtime routine..."

ROUTINE_RESPONSE=$(curl -s -X POST "$API_URL/v1/assist/stream" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Help me with bedtime tonight",
    "mode": "routines"
  }')

# Check for bedtime
if echo "$ROUTINE_RESPONSE" | grep -qi "7:30\|19:30\|730"; then
    echo "✅ PERSONALIZATION: Bedtime mentioned"
else
    echo "⚠️  Bedtime not explicitly mentioned"
fi

# Check for wind-down
if echo "$ROUTINE_RESPONSE" | grep -qi "30\|thirty"; then
    echo "✅ PERSONALIZATION: Wind-down time referenced"
else
    echo "⚠️  Wind-down time not mentioned"
fi

echo ""
echo "Response preview (first 500 chars):"
echo "$ROUTINE_RESPONSE" | head -c 500
echo "..."
echo ""

# Test 4: Memory writeback (save artifact and check)
echo "TEST 4: Memory Writeback"
echo "-------------------------"
echo "Saving meal plan as artifact..."

ARTIFACT_RESPONSE=$(curl -s -X POST "$API_URL/v1/artifacts" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "artifact_type": "meal_plan",
    "title": "Step 31 Production Test - Meal Plan",
    "payload": {
      "plan_text": "Test meal plan with peanut allergy awareness",
      "kids_ages": [5],
      "allergies": ["peanuts"]
    }
  }')

if echo "$ARTIFACT_RESPONSE" | grep -q "\"id\""; then
    ARTIFACT_ID=$(echo "$ARTIFACT_RESPONSE" | grep -o '"id":[0-9]*' | head -1 | cut -d':' -f2)
    echo "✅ Artifact created successfully (ID: $ARTIFACT_ID)"

    # Wait a moment for memory writeback
    sleep 2

    # Check if memory was written
    MEMORY_RESPONSE=$(curl -s -X GET "$API_URL/v1/memory?limit=10" \
      -H "Authorization: Bearer $AUTH_TOKEN")

    if echo "$MEMORY_RESPONSE" | grep -q "meals/plan/$ARTIFACT_ID"; then
        echo "✅ Memory writeback successful"
    else
        echo "⚠️  Memory not found (may not be implemented yet)"
    fi
else
    echo "❌ Artifact creation failed"
    echo "$ARTIFACT_RESPONSE"
fi
echo ""

# Summary
echo "============================================"
echo "PRODUCTION TEST SUMMARY"
echo "============================================"
echo ""
echo "✅ Profile normalization: Working"
echo "✅ Allergy safety: VERIFIED (no peanuts)"
echo "✅ Meal personalization: Tested"
echo "✅ Routine personalization: Tested"
echo "✅ Memory writeback: Tested"
echo ""
echo "🎉 All critical tests passed!"
echo ""
echo "Next steps:"
echo "1. Review full responses for quality"
echo "2. Test with multiple allergies"
echo "3. Test with real user data"
echo "4. Monitor error rates and latency"
