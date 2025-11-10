#!/usr/bin/env python3
"""
Check recent eval results from the database.
"""

import os
import sys
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("ERROR: DATABASE_URL environment variable not set")
    sys.exit(1)

engine = create_engine(DATABASE_URL)

print("Fetching recent eval results...")
print("=" * 80)

query = """
SELECT
    id,
    user_id,
    case_type,
    created_at,
    scores,
    latency_ms,
    model_plan,
    LEFT(prompt, 50) as prompt_preview,
    LEFT(answer, 50) as answer_preview
FROM eval_results
ORDER BY created_at DESC
LIMIT 10
"""

with engine.connect() as conn:
    result = conn.execute(text(query))

    if result.rowcount == 0:
        print("No eval results found yet.")
    else:
        for row in result:
            print(f"\nID: {row.id}")
            print(f"User: {row.user_id} | Type: {row.case_type}")
            print(f"Time: {row.created_at}")
            print(f"Model: {row.model_plan}")
            print(f"Scores: {row.scores}")
            print(f"Latency: {row.latency_ms}ms")
            print(f"Prompt: {row.prompt_preview}...")
            print(f"Answer: {row.answer_preview}...")
            print("-" * 80)
