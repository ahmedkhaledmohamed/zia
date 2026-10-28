#!/bin/bash

# Test script for Step 19: Cost & Latency Controls
# Tests model routing and Redis caching functionality

echo "=========================================="
echo "Step 19: Cost & Latency Controls Testing"
echo "=========================================="
echo ""

BASE_URL="https://parenting-assistant-platform-39b47.ondigitalocean.app"

# Test 1: Cache MISS (first request)
echo "TEST 1: First request (should be cache MISS)"
echo "----------------------------------------------"
echo "Request: Quick healthy dinner for toddler"
echo ""

RESPONSE1=$(curl -s -X POST "$BASE_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "quick healthy dinner for toddler", "mode": "meals"}')

echo "$RESPONSE1" | grep -o '"event":"[^"]*"' | head -5
echo ""

# Extract metadata from response
PLANNING_MODEL1=$(echo "$RESPONSE1" | grep -o '"planning_model":"[^"]*"' | head -1 | cut -d'"' -f4)
SYNTHESIS_MODEL1=$(echo "$RESPONSE1" | grep -o '"synthesis_model":"[^"]*"' | head -1 | cut -d'"' -f4)
PLANNING_CACHE1=$(echo "$RESPONSE1" | grep -o '"planning_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)
SYNTHESIS_CACHE1=$(echo "$RESPONSE1" | grep -o '"synthesis_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)

echo "First request metadata:"
echo "  Planning model: $PLANNING_MODEL1"
echo "  Planning cache hit: $PLANNING_CACHE1"
echo "  Synthesis model: $SYNTHESIS_MODEL1"
echo "  Synthesis cache hit: $SYNTHESIS_CACHE1"
echo ""

# Wait a moment
sleep 2

# Test 2: Cache HIT (second identical request within TTL)
echo "TEST 2: Second request (should be cache HIT)"
echo "----------------------------------------------"
echo "Request: Quick healthy dinner for toddler (same as Test 1)"
echo ""

RESPONSE2=$(curl -s -X POST "$BASE_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "quick healthy dinner for toddler", "mode": "meals"}')

echo "$RESPONSE2" | grep -o '"event":"[^"]*"' | head -5
echo ""

# Extract metadata from response
PLANNING_MODEL2=$(echo "$RESPONSE2" | grep -o '"planning_model":"[^"]*"' | head -1 | cut -d'"' -f4)
SYNTHESIS_MODEL2=$(echo "$RESPONSE2" | grep -o '"synthesis_model":"[^"]*"' | head -1 | cut -d'"' -f4)
PLANNING_CACHE2=$(echo "$RESPONSE2" | grep -o '"planning_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)
SYNTHESIS_CACHE2=$(echo "$RESPONSE2" | grep -o '"synthesis_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)

echo "Second request metadata:"
echo "  Planning model: $PLANNING_MODEL2"
echo "  Planning cache hit: $PLANNING_CACHE2"
echo "  Synthesis model: $SYNTHESIS_MODEL2"
echo "  Synthesis cache hit: $SYNTHESIS_CACHE2"
echo ""

# Test 3: Different mode (routine) - should be cache MISS
echo "TEST 3: Different mode - routine (should be cache MISS)"
echo "--------------------------------------------------------"
echo "Request: Bedtime routine for toddler"
echo ""

RESPONSE3=$(curl -s -X POST "$BASE_URL/v1/assist/stream" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "goal": "bedtime routine for toddler", "mode": "routines"}')

echo "$RESPONSE3" | grep -o '"event":"[^"]*"' | head -5
echo ""

# Extract metadata from response
ROUTINE_PLANNING_MODEL=$(echo "$RESPONSE3" | grep -o '"planning_model":"[^"]*"' | head -1 | cut -d'"' -f4)
ROUTINE_SYNTHESIS_MODEL=$(echo "$RESPONSE3" | grep -o '"synthesis_model":"[^"]*"' | head -1 | cut -d'"' -f4)
ROUTINE_PLANNING_CACHE=$(echo "$RESPONSE3" | grep -o '"planning_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)
ROUTINE_SYNTHESIS_CACHE=$(echo "$RESPONSE3" | grep -o '"synthesis_cache_hit":[^,}]*' | head -1 | cut -d':' -f2)

echo "Routine request metadata:"
echo "  Planning model: $ROUTINE_PLANNING_MODEL"
echo "  Planning cache hit: $ROUTINE_PLANNING_CACHE"
echo "  Synthesis model: $ROUTINE_SYNTHESIS_MODEL"
echo "  Synthesis cache hit: $ROUTINE_SYNTHESIS_CACHE"
echo ""

# Summary
echo "=========================================="
echo "TEST SUMMARY"
echo "=========================================="
echo ""

echo "Expected behavior:"
echo "  1. First request: cache_hit = false (cache MISS)"
echo "  2. Second request: cache_hit = true (cache HIT)"
echo "  3. Routine request: cache_hit = false (different intent)"
echo ""

echo "Actual results:"
if [ "$PLANNING_CACHE1" == "false" ] && [ "$SYNTHESIS_CACHE1" == "false" ]; then
  echo "  ✅ Test 1: Cache MISS confirmed"
else
  echo "  ❌ Test 1: Expected cache MISS, got planning=$PLANNING_CACHE1, synthesis=$SYNTHESIS_CACHE1"
fi

if [ "$PLANNING_CACHE2" == "true" ] && [ "$SYNTHESIS_CACHE2" == "true" ]; then
  echo "  ✅ Test 2: Cache HIT confirmed"
else
  echo "  ❌ Test 2: Expected cache HIT, got planning=$PLANNING_CACHE2, synthesis=$SYNTHESIS_CACHE2"
fi

if [ "$ROUTINE_PLANNING_CACHE" == "false" ] && [ "$ROUTINE_SYNTHESIS_CACHE" == "false" ]; then
  echo "  ✅ Test 3: Cache MISS confirmed (different intent)"
else
  echo "  ❌ Test 3: Expected cache MISS, got planning=$ROUTINE_PLANNING_CACHE, synthesis=$ROUTINE_SYNTHESIS_CACHE"
fi

echo ""
echo "Model routing verification:"
echo "  Cheap model: openai/gpt-4o-mini"
echo "  Expensive model: anthropic/claude-3-5-sonnet-20241022"
echo ""
echo "  Meal planning used: $PLANNING_MODEL1 (planning), $SYNTHESIS_MODEL1 (synthesis)"
echo "  Routine used: $ROUTINE_PLANNING_MODEL (planning), $ROUTINE_SYNTHESIS_MODEL (synthesis)"
echo ""
echo "=========================================="
echo "Step 19 Testing Complete"
echo "=========================================="
