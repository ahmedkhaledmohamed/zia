"""Ingest meal planning recipes into RAG

Revision ID: 2025_11_19_000001
Revises: 2025_11_17_000001
Create Date: 2025-11-19

"""
from alembic import op
import os
import glob
import json
from pathlib import Path

# revision identifiers, used by Alembic.
revision = '2025_11_19_000001'
down_revision = '2025_11_17_000001'
branch_labels = None
depends_on = None


def upgrade():
    """
    Ingest meal planning seed data into rag_documents table.

    This migration runs the RAG ingestion for meal planning recipes
    to populate the vector database with searchable recipe knowledge.

    NOTE: This migration calls the standalone ingestion script.
    If the script fails, you can manually run:
        python -m scripts.ingest_meal_recipes
    """
    import subprocess
    import sys

    gateway_path = Path(__file__).parent.parent.parent
    script_path = gateway_path / "scripts" / "ingest_meal_recipes.py"

    print(f"[migration] Running meal recipe ingestion script: {script_path}")

    # Run the ingestion script
    result = subprocess.run(
        [sys.executable, "-m", "scripts.ingest_meal_recipes"],
        cwd=str(gateway_path),
        capture_output=True,
        text=True
    )

    # Print output
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)

    if result.returncode != 0:
        raise RuntimeError(f"Meal recipe ingestion failed with exit code {result.returncode}")


def downgrade():
    """
    Remove meal planning recipes from rag_documents.

    This removes all documents with domain='meal_planning' that were ingested
    from the seed data files.
    """
    conn = op.get_bind()

    # Delete meal planning documents
    conn.execute("""
        DELETE FROM rag_documents
        WHERE meta->>'domain' = 'meal_planning'
        AND meta->>'source_path' LIKE '%data/seed/%'
    """)

    print("[migration] Removed meal planning recipes from RAG")
