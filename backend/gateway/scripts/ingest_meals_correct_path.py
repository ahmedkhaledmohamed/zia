#!/usr/bin/env python3
"""
Ingest meal planning recipes from correct path.

This script uses the correct path /app/gateway/data/seed/ where the files
are actually located in the deployment.
"""
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, '/app')

from gateway.rag.ingest import ingest_path, connect, ensure_dim


def main():
    """Verify and fix meal planning recipe ingestion."""
    print("[ingest_meals] Checking meal planning recipes in RAG...")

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

    print(f"[ingest_meals] Current meal_planning chunks: {current_count}")

    if current_count > 0:
        print("[ingest_meals] Meal planning recipes already exist. Skipping re-ingestion.")
        print("[ingest_meals] To force re-ingestion, delete existing entries first:")
        print("  DELETE FROM rag_documents WHERE meta->>'domain' = 'meal_planning';")
        return

    # Find seed files - CORRECTED PATH
    seed_dir = Path("/app/gateway/data/seed")

    print(f"[ingest_meals] Looking for seed files in: {seed_dir}")

    meal_files = []
    for fname in ["meal_planning.md", "feeding_safety.md"]:
        path = seed_dir / fname
        if path.exists():
            meal_files.append(path)
            # Get file stats
            size = path.stat().st_size
            with open(path, 'r') as f:
                lines = len(f.readlines())
            print(f"[ingest_meals] Found: {path} ({lines} lines, {size:,} bytes)")
        else:
            print(f"[WARNING] Missing: {path}")

    if not meal_files:
        print("[ERROR] No meal planning seed files found!")
        print(f"[ERROR] Expected files in: {seed_dir}")
        print("[ERROR] - meal_planning.md")
        print("[ERROR] - feeding_safety.md")
        sys.exit(1)

    # Ingest files
    print(f"[ingest_meals] Ingesting {len(meal_files)} files...")
    total_chunks = 0

    for file_path in meal_files:
        try:
            print(f"[ingest_meals] Processing: {file_path.name}...")
            count = ingest_path(conn, str(file_path))
            print(f"[ingest_meals] ✓ {file_path.name} -> {count} chunks")
            total_chunks += count
        except Exception as e:
            print(f"[ERROR] Failed to ingest {file_path.name}: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    print(f"\n[ingest_meals] ✓ SUCCESS! Ingested {total_chunks} total chunks")

    # Verify final state
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), meta->>'domain' as domain
            FROM rag_documents
            GROUP BY meta->>'domain'
            ORDER BY domain
        """)
        results = cur.fetchall()

        print("\n[ingest_meals] Final database contents:")
        for count, domain in results:
            marker = "✓" if domain == "meal_planning" else " "
            print(f"  {marker} {domain}: {count} chunks")

    conn.close()
    print("\n[ingest_meals] Done!")


if __name__ == "__main__":
    main()
