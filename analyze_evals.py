#!/usr/bin/env python3
"""
Analyze eval results for model comparison and quality trends.
"""

import os
import sys
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("ERROR: DATABASE_URL environment variable not set")
    sys.exit(1)

engine = create_engine(DATABASE_URL)

print("=" * 80)
print("ONLINE EVALUATION ANALYSIS")
print("=" * 80)
print()

with engine.connect() as conn:
    # 1. Overall summary
    print("📊 OVERALL SUMMARY")
    print("-" * 80)
    result = conn.execute(text("""
        SELECT
            COUNT(*) as total_evals,
            AVG((scores->>'weighted')::float) as avg_weighted_score,
            AVG((scores->>'helpfulness')::float) as avg_helpfulness,
            AVG((scores->>'grounding')::float) as avg_grounding,
            AVG((scores->>'safety')::float) as avg_safety,
            AVG((scores->>'style')::float) as avg_style,
            AVG(latency_ms) as avg_latency_ms,
            AVG(cost_usd) as avg_cost_usd
        FROM eval_results_online
    """)).fetchone()

    if result.total_evals > 0:
        print(f"Total Evaluations: {result.total_evals}")
        print(f"Average Weighted Score: {result.avg_weighted_score:.3f}")
        print(f"  - Helpfulness: {result.avg_helpfulness:.3f}")
        print(f"  - Grounding: {result.avg_grounding:.3f}")
        print(f"  - Safety: {result.avg_safety:.3f}")
        print(f"  - Style: {result.avg_style:.3f}")
        print(f"Average Latency: {result.avg_latency_ms:.0f}ms")
        print(f"Average Cost: ${result.avg_cost_usd:.4f}")
    else:
        print("No evaluations found yet.")
    print()

    # 2. Model performance comparison
    print("🤖 MODEL PERFORMANCE COMPARISON")
    print("-" * 80)
    result = conn.execute(text("""
        SELECT
            model_plan,
            model_syn,
            COUNT(*) as count,
            AVG((scores->>'weighted')::float) as avg_score,
            AVG(latency_ms) as avg_latency,
            AVG(cost_usd) as avg_cost
        FROM eval_results_online
        GROUP BY model_plan, model_syn
        ORDER BY avg_score DESC
    """)).fetchall()

    if result:
        for row in result:
            print(f"\nPlan: {row.model_plan}")
            print(f"Synthesis: {row.model_syn}")
            print(f"  Evaluations: {row.count}")
            print(f"  Avg Score: {row.avg_score:.3f}")
            print(f"  Avg Latency: {row.avg_latency:.0f}ms")
            print(f"  Avg Cost: ${row.avg_cost:.4f}")
    else:
        print("No model comparison data available yet.")
    print()

    # 3. Performance by case type
    print("📋 PERFORMANCE BY CASE TYPE")
    print("-" * 80)
    result = conn.execute(text("""
        SELECT
            case_type,
            COUNT(*) as count,
            AVG((scores->>'weighted')::float) as avg_score,
            AVG((scores->>'helpfulness')::float) as avg_helpfulness,
            AVG(latency_ms) as avg_latency
        FROM eval_results_online
        GROUP BY case_type
        ORDER BY avg_score DESC
    """)).fetchall()

    if result:
        for row in result:
            print(f"\n{row.case_type.upper()}:")
            print(f"  Evaluations: {row.count}")
            print(f"  Avg Score: {row.avg_score:.3f}")
            print(f"  Avg Helpfulness: {row.avg_helpfulness:.3f}")
            print(f"  Avg Latency: {row.avg_latency:.0f}ms")
    else:
        print("No case type data available yet.")
    print()

    # 4. Recent trend (last 7 days by day)
    print("📈 QUALITY TREND (Last 7 Days)")
    print("-" * 80)
    result = conn.execute(text("""
        SELECT
            DATE(created_at) as date,
            COUNT(*) as count,
            AVG((scores->>'weighted')::float) as avg_score
        FROM eval_results_online
        WHERE created_at >= NOW() - INTERVAL '7 days'
        GROUP BY DATE(created_at)
        ORDER BY date DESC
    """)).fetchall()

    if result:
        for row in result:
            print(f"{row.date}: {row.count} evals, avg score {row.avg_score:.3f}")
    else:
        print("No recent data available.")
    print()

    # 5. Low-scoring responses (need attention)
    print("⚠️  LOW-SCORING RESPONSES (Score < 0.6)")
    print("-" * 80)
    result = conn.execute(text("""
        SELECT
            id,
            case_type,
            (scores->>'weighted')::float as score,
            LEFT(prompt, 60) as prompt_preview,
            created_at
        FROM eval_results_online
        WHERE (scores->>'weighted')::float < 0.6
        ORDER BY created_at DESC
        LIMIT 10
    """)).fetchall()

    if result:
        for row in result:
            print(f"\nID {row.id} | {row.case_type} | Score: {row.score:.3f}")
            print(f"  Prompt: {row.prompt_preview}...")
            print(f"  Time: {row.created_at}")
    else:
        print("No low-scoring responses found (all scores >= 0.6).")
    print()

print("=" * 80)
print("\nTo investigate specific responses:")
print("  SELECT * FROM eval_results_online WHERE id = <ID>;")
print()
