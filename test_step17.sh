#!/bin/bash

TOKEN="eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjoxNzk0NDE4MDI1LCJpc3MiOiJwYXJlbnRpbmctYXNzaXN0YW50IiwiYXVkIjoiY29tLnlvdXJjb21wYW55LlBhcmVudGluZ0Fzc2lzdGFudCJ9.PoyMxJ_hMaNiEpq3TDgWsx_A2h1oq_K7jCpcNPmx9ohQaCFmUqCjISS32gk-DaoOGMTGnUuKLKnZ-5xdief1qcXSZKQrTNI-z2m9cJ5qWDtqMKVycSStajvvxG421WgDwI_xkh5bMU9CoqjaAumbnM5bEvUlHKL5kDLEVjVQA0t1Ok9nXMtcezAQQvZEyLdG02VAZX2kp2cevjd4iU6R2KBetd1NOcHuyzvZrfTNIFvjWxA9C8LmTFV52FVWlUyRalUsBeSqeL86p7W5Y6Gwi43zbjmW5Nb1ptuXXIUc-U-hwNKyZubVfKxWDgaivENZyb4RPvYknI5_zPKGbZdIiQ"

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
