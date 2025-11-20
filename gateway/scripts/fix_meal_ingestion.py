#!/usr/bin/env python3
"""
Fix meal planning recipe ingestion.

This script ensures meal planning recipes are properly ingested into RAG.
It can be run multiple times safely (idempotent).

Usage:
  In production (DigitalOcean):
    doctl apps create-deployment <app-id> --wait
    # Then via console or SSH:
    python -m scripts.fix_meal_ingestion

  Locally (if DATABASE_URL is set):
    python -m scripts.fix_meal_ingestion
"""
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from gateway.rag.ingest import ingest_path, connect, ensure_dim


def main():
    """Verify and fix meal planning recipe ingestion."""
    print("[fix_meal_ingestion] Checking meal planning recipes in RAG...")

    # Connect to database
    try:
        conn = connect()
    except Exception as e:
        print(f"[ERROR] Failed to connect to database: {e}")
        print("Make sure DATABASE_URL is set correctly")
        sys.exit(1)

    ensure_dim(conn)

    # Check current state
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*)
            FROM rag_documents
            WHERE meta->>'domain' = 'meal_planning'
        """)
        current_count = cur.fetchone()[0]

    print(f"[fix_meal_ingestion] Current meal_planning chunks: {current_count}")

    if current_count > 0:
        print("[fix_meal_ingestion] Meal planning recipes already exist. Skipping re-ingestion.")
        print("[fix_meal_ingestion] To force re-ingestion, delete existing entries first:")
        print("  DELETE FROM rag_documents WHERE meta->>'domain' = 'meal_planning';")
        return

    # Find seed files
    gateway_dir = Path(__file__).parent.parent
    seed_dir = gateway_dir / "data" / "seed"

    print(f"[fix_meal_ingestion] Looking for seed files in: {seed_dir}")

    meal_files = []
    for fname in ["meal_planning.md", "feeding_safety.md"]:
        path = seed_dir / fname
        if path.exists():
            meal_files.append(path)
            print(f"[fix_meal_ingestion] Found: {path}")
        else:
            print(f"[WARNING] Missing: {path}")

    if not meal_files:
        print("[ERROR] No meal planning seed files found!")
        print(f"[ERROR] Expected files in: {seed_dir}")
        print("[ERROR] - meal_planning.md")
        print("[ERROR] - feeding_safety.md")
        sys.exit(1)

    # Ingest files
    print(f"[fix_meal_ingestion] Ingesting {len(meal_files)} files...")
    total_chunks = 0

    for file_path in meal_files:
        try:
            print(f"[fix_meal_ingestion] Processing: {file_path.name}...")
            count = ingest_path(conn, str(file_path))
            print(f"[fix_meal_ingestion] ✓ {file_path.name} -> {count} chunks")
            total_chunks += count
        except Exception as e:
            print(f"[ERROR] Failed to ingest {file_path.name}: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    print(f"\n[fix_meal_ingestion] ✓ SUCCESS! Ingested {total_chunks} total chunks")

    # Verify final state
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), meta->>'domain' as domain
            FROM rag_documents
            GROUP BY meta->>'domain'
            ORDER BY domain
        """)
        results = cur.fetchall()

        print("\n[fix_meal_ingestion] Final database contents:")
        for count, domain in results:
            marker = "✓" if domain == "meal_planning" else " "
            print(f"  {marker} {domain}: {count} chunks")

    conn.close()
    print("\n[fix_meal_ingestion] Done!")


if __name__ == "__main__":
    main()
