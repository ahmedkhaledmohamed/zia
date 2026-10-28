#!/usr/bin/env python3
"""
One-time script to ingest meal planning recipes into RAG.

This can be run as:
- A local script: python -m scripts.ingest_meal_recipes
- In production: doctl apps create-deployment <app-id> --force-rebuild
  Or manually: heroku run python -m scripts.ingest_meal_recipes (if using Heroku)
  Or via DO console: python -m scripts.ingest_meal_recipes
"""
import os
import sys
from pathlib import Path

# Add parent directory to path to import gateway modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from gateway.rag.ingest import ingest_path, connect, ensure_dim


def main():
    """Ingest meal planning seed data."""
    print("[ingest_meal_recipes] Starting meal planning recipe ingestion...")

    # Connect to database
    conn = connect()
    ensure_dim(conn)

    # Find seed data directories
    # There are two locations:
    # 1. gateway/data/seed/ - meal planning files
    # 2. gateway/gateway/data/seed/ - nested structure (routines, etc.)
    gateway_dir = Path(__file__).parent.parent
    platform_root = gateway_dir.parent

    seed_dir_1 = platform_root / "gateway" / "data" / "seed"
    seed_dir_2 = gateway_dir / "data" / "seed"

    # Ingest meal planning files from first location
    meal_files = []

    if seed_dir_1.exists():
        meal_files.extend([
            seed_dir_1 / "meal_planning.md",
            seed_dir_1 / "feeding_safety.md",
        ])
    else:
        print(f"[WARNING] Seed directory not found: {seed_dir_1}")

    if seed_dir_2.exists():
        # Also check second location
        for f in ["meal_planning.md", "feeding_safety.md"]:
            path = seed_dir_2 / f
            if path.exists() and path not in meal_files:
                meal_files.append(path)
    else:
        print(f"[WARNING] Seed directory not found: {seed_dir_2}")

    if not meal_files:
        print("[ERROR] No meal planning seed files found!")
        sys.exit(1)

    total_chunks = 0
    for file_path in meal_files:
        if file_path.exists():
            try:
                count = ingest_path(conn, str(file_path))
                print(f"[ingest_meal_recipes] {file_path.name} -> {count} chunks")
                total_chunks += count
            except Exception as e:
                print(f"[ERROR] Failed to ingest {file_path.name}: {e}")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        else:
            print(f"[WARNING] File not found: {file_path}")

    print(f"[ingest_meal_recipes] ✓ Complete! Total chunks ingested: {total_chunks}")

    # Verify ingestion
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), meta->>'domain' as domain
            FROM rag_documents
            GROUP BY meta->>'domain'
            ORDER BY domain
        """)
        results = cur.fetchall()
        print("\n[ingest_meal_recipes] Database contents:")
        for count, domain in results:
            print(f"  - {domain}: {count} chunks")

    conn.close()


if __name__ == "__main__":
    main()
