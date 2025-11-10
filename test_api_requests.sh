#!/bin/bash
# Make 25 API requests to trigger eval sampling (5% = ~1-2 evals expected)

echo "Making 25 API requests to test eval worker..."
echo "With 5% sampling, we expect 1-2 evals to be triggered"
echo ""

for i in {1..25}
do
  echo "Request $i:"
  curl -s -X POST https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/assist/stream \
    -H 'Content-Type: application/json' \
    -d '{"user_id": 999, "goal": "quick healthy snack for toddler", "mode": "meals"}' \
    | head -5
  echo ""
  sleep 1
done

echo "✅ All requests completed!"
echo "Now check the eval-worker logs:"
echo "  doctl apps logs 76170caa-e6fc-4140-879d-92380fd4d725 eval-worker --follow"
