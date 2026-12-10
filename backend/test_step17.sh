#!/bin/bash

: "${TOKEN:?Set TOKEN to a locally issued test access token before running this script.}"

echo "======================================"
echo "Step 17: Testing Personalization & Memory API"
echo "======================================"
echo ""

echo "1️⃣  Test: GET /v1/memory/profile (auto-create)"
curl -s http://localhost:8000/v1/memory/profile -H "Authorization: Bearer $TOKEN" | jq '.'
echo ""

echo "2️⃣  Test: PATCH /v1/memory/profile (update household)"
curl -s -X PATCH http://localhost:8000/v1/memory/profile \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"household": {"kids": [{"name": "Emma", "age": 3}], "dietary_restrictions": ["nut-free"]}}' | jq '.'
echo ""

echo "3️⃣  Test: POST /v1/memory/upsert (add memory)"
curl -s -X POST http://localhost:8000/v1/memory/upsert \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"kind": "preference", "key": "favorite_meal", "value": {"text": "Emma loves pasta with butter"}}' | jq '.'
echo ""

echo "4️⃣  Test: POST /v1/memory/query (retrieve memories)"
curl -s -X POST http://localhost:8000/v1/memory/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"limit": 10}' | jq '.'
echo ""

echo "5️⃣  Test: GET /v1/memory/profile (verify updates)"
curl -s http://localhost:8000/v1/memory/profile -H "Authorization: Bearer $TOKEN" | jq '.'
echo ""

echo "======================================"
echo "✅ All tests completed!"
echo "======================================"
