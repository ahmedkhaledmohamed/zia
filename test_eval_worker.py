#!/usr/bin/env python3
"""
Test script to directly enqueue an eval job to Redis.
This bypasses the 5% sampling and guarantees the eval-worker will process it.
"""

import os
import sys
import redis
import json

# Use production REDIS_URL
REDIS_URL = os.getenv("REDIS_URL")

if not REDIS_URL:
    print("ERROR: REDIS_URL environment variable not set")
    print("Set it to your production Redis URL")
    sys.exit(1)

# Test payload
test_payload = {
    "user_id": 999,
    "case_type": "meals",
    "prompt": "Quick healthy snack for a 2-year-old",
    "answer": "Here are some healthy snack ideas:\n1. Apple slices with peanut butter\n2. Cheese cubes\n3. Yogurt with berries\n4. Whole grain crackers",
    "model_plan": "anthropic/claude-3-5-sonnet-20241022",
    "model_syn": "anthropic/claude-3-5-haiku-20241022",
    "latency_ms": 1500,
    "tokens_prompt": 50,
    "tokens_completion": 100,
    "cost_usd": 0.002,
    "expect": {}
}

# Connect to Redis and enqueue
print(f"Connecting to Redis: {REDIS_URL[:30]}...")
r = redis.from_url(REDIS_URL, decode_responses=True)

print("Enqueuing test eval job...")
r.lpush("online_eval_queue", json.dumps(test_payload))

print("✅ Test eval job enqueued!")
print("\nNow watch the eval-worker logs:")
print("  doctl apps logs 76170caa-e6fc-4140-879d-92380fd4d725 eval-worker --follow")
print("\nYou should see an 'eval_scored' event within 10 seconds.")
