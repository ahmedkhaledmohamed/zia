#!/usr/bin/env python3
"""
Simple database viewer for eval results.
"""

import os
import sys

try:
    from sqlalchemy import create_engine, text, inspect
except ImportError:
    print("Installing sqlalchemy...")
    os.system("pip3 install sqlalchemy psycopg2-binary")
    from sqlalchemy import create_engine, text, inspect

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("ERROR: DATABASE_URL environment variable not set")
    print("\nUsage:")
    print('  export DATABASE_URL="postgresql://..."')
    print("  python3 view_database.py")
    sys.exit(1)

engine = create_engine(DATABASE_URL)

print("=" * 80)
print("DATABASE VIEWER")
print("=" * 80)
print()

# Show all tables
print("📋 TABLES IN DATABASE")
print("-" * 80)
inspector = inspect(engine)
tables = inspector.get_table_names()
for table in tables:
    print(f"  - {table}")
print()

# Show eval_results_online table
print("📊 EVAL RESULTS")
print("-" * 80)

with engine.connect() as conn:
    # Count
    result = conn.execute(text("SELECT COUNT(*) FROM eval_results_online")).fetchone()
    print(f"Total records: {result[0]}")
    print()

    if result[0] > 0:
        # Show recent 10
        print("Recent 10 evaluations:")
        print()

        results = conn.execute(text("""
            SELECT
                id,
                user_id,
                case_type,
                model_plan,
                scores,
                latency_ms,
                cost_usd,
                created_at,
                LEFT(prompt, 60) as prompt_preview
            FROM eval_results_online
            ORDER BY created_at DESC
            LIMIT 10
        """)).fetchall()

        for row in results:
            print(f"ID: {row.id} | User: {row.user_id} | Type: {row.case_type}")
            print(f"Time: {row.created_at}")
            print(f"Model: {row.model_plan}")
            print(f"Scores: {row.scores}")
            print(f"Performance: {row.latency_ms}ms, ${row.cost_usd:.4f}")
            print(f"Prompt: {row.prompt_preview}...")
            print("-" * 80)
    else:
        print("No eval results found yet.")

print()
print("To query specific data:")
print('  python3 -c "from sqlalchemy import create_engine, text; \\')
print('    engine = create_engine(\\"{}\\\"); \\'.format(DATABASE_URL[:30] + "..."))
print('    print(engine.connect().execute(text(\\"SELECT * FROM eval_results_online\\")).fetchall())"')
