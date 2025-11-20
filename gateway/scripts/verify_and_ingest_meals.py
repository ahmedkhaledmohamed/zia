#!/usr/bin/env python3
"""
Verify seed files exist and run meal planning ingestion.

This script can be run via console to manually ingest meal planning recipes.
"""
import os
import sys
from pathlib import Path

# Add gateway to path
sys.path.insert(0, '/app')

from gateway.rag.ingest import ingest_path, connect

def main():
    """Verify and ingest meal planning recipes."""
    print("[verify_and_ingest] Starting...")

    # Check for seed files
    seed_paths = [
        "/app/gateway/data/seed/meal_planning.md",
        "/app/gateway/data/seed/feeding_safety.md"
    ]

    print("\n[verify_and_ingest] Checking for seed files...")
    for path in seed_paths:
        if os.path.exists(path):
            size = os.path.getsize(path)
            with open(path, 'r') as f:
                lines = len(f.readlines())
            print(f"  ✓ {path} ({lines} lines, {size} bytes)")
        else:
            print(f"  ✗ {path} NOT FOUND")

    # Connect to database
    print("\n[verify_and_ingest] Connecting to database...")
    try:
        conn = connect()
        print("  ✓ Database connected")
    except Exception as e:
        print(f"  ✗ Database connection failed: {e}")
        return 1

    # Check current state
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*)
            FROM rag_documents
            WHERE meta->>'domain' = 'meal_planning'
        """)
        current_count = cur.fetchone()[0]

    print(f"\n[verify_and_ingest] Current meal_planning chunks in database: {current_count}")

    if current_count > 0:
        print("[verify_and_ingest] Recipes already ingested. To re-ingest, delete first:")
        print("  DELETE FROM rag_documents WHERE meta->>'domain' = 'meal_planning';")
        return 0

    # Ingest files
    print("\n[verify_and_ingest] Ingesting seed files...")
    total_chunks = 0

    for file_path in seed_paths:
        if os.path.exists(file_path):
            try:
                count = ingest_path(conn, file_path)
                print(f"  ✓ {Path(file_path).name} -> {count} chunks")
                total_chunks += count
            except Exception as e:
                print(f"  ✗ {Path(file_path).name} failed: {e}")
                import traceback
                traceback.print_exc()
                return 1

    print(f"\n[verify_and_ingest] ✓ SUCCESS! Ingested {total_chunks} total chunks")

    # Verify final state
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), meta->>'domain' as domain
            FROM rag_documents
            GROUP BY meta->>'domain'
            ORDER BY domain
        """)
        results = cur.fetchall()

        print("\n[verify_and_ingest] Final database state:")
        for count, domain in results:
            marker = "✓" if domain == "meal_planning" else " "
            print(f"  {marker} {domain}: {count} chunks")

    conn.close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
