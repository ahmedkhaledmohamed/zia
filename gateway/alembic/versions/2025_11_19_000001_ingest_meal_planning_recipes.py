"""Ingest meal planning recipes into RAG

Revision ID: 2025_11_19_000001
Revises: 2025_11_17_000001
Create Date: 2025-11-19

"""
from alembic import op
import os
import json
from pathlib import Path
import sys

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

    If this fails, you can manually run:
        python -m scripts.ingest_meal_recipes
    """
    # Import ingestion utilities directly
    gateway_path = Path(__file__).parent.parent.parent
    if str(gateway_path) not in sys.path:
        sys.path.insert(0, str(gateway_path))

    from gateway.rag.utils import chunks, normalize_ws, min_words, doc_id_for_path
    from gateway.ai.embed_client import embed_texts

    # Configuration
    CHUNK_SIZE = int(os.getenv("INGEST_CHUNK_SIZE", "900"))
    OVERLAP = int(os.getenv("INGEST_CHUNK_OVERLAP", "150"))
    MIN_WORDS = int(os.getenv("INGEST_MIN_WORDS", "15"))

    def kv_meta(path: str) -> dict:
        """Infer metadata from file path."""
        lower = path.lower()
        domain = "general"

        if "meal" in lower or "nutrition" in lower or "recipe" in lower:
            domain = "meal_planning"
        elif "sleep" in lower or "bedtime" in lower:
            domain = "sleep"
        elif "routine" in lower:
            domain = "routines"
        elif "safety" in lower:
            domain = "safety"
        elif "discipline" in lower:
            domain = "discipline"
        elif "development" in lower or "milestone" in lower:
            domain = "development"
        elif "tip" in lower:
            domain = "tips"

        return {
            "source_path": path,
            "domain": domain,
            "lang": "en",
            "version": 1
        }

    def ingest_file(conn, file_path: str) -> int:
        """Ingest a single file with chunking and embeddings."""
        # Load and normalize text
        with open(file_path, 'r', encoding='utf-8') as f:
            text = normalize_ws(f.read())

        if not text:
            return 0

        doc_id = doc_id_for_path(file_path)
        meta = kv_meta(file_path)

        # Create chunks with overlap
        segs = [c for c in chunks(text, CHUNK_SIZE, OVERLAP) if min_words(c) >= MIN_WORDS]
        if not segs:
            return 0

        # Batch embed for efficiency
        embs = embed_texts(segs)
        if len(embs) != len(segs):
            raise RuntimeError("Embedding count mismatch")

        # Upsert each chunk
        count = 0
        for i, (seg, emb) in enumerate(zip(segs, embs)):
            conn.execute("""
                INSERT INTO rag_documents (doc_id, chunk_id, content, meta, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (doc_id, chunk_id) DO UPDATE
                SET content = EXCLUDED.content,
                    meta = EXCLUDED.meta,
                    embedding = EXCLUDED.embedding
            """, (doc_id, i, seg, json.dumps(meta), emb))
            count += 1

        return count

    print("[migration] Starting meal planning recipe ingestion...")

    # Get database connection from alembic
    conn = op.get_bind()

    # Find seed data directories
    # In production, we're in /app/alembic/versions/
    # gateway code is at /app/
    seed_dir = gateway_path / "data" / "seed"

    print(f"[migration] Looking for seed files in: {seed_dir}")

    # Ingest meal planning files
    meal_files = []
    if seed_dir.exists():
        for fname in ["meal_planning.md", "feeding_safety.md"]:
            path = seed_dir / fname
            if path.exists():
                meal_files.append(path)

    if not meal_files:
        print(f"[migration] WARNING: No meal planning files found in {seed_dir}")
        print("[migration] Skipping ingestion - run manually with: python -m scripts.ingest_meal_recipes")
        return

    total_chunks = 0
    for file_path in meal_files:
        try:
            count = ingest_file(conn, str(file_path))
            print(f"[migration] Ingested {file_path.name} -> {count} chunks")
            total_chunks += count
        except Exception as e:
            print(f"[migration][ERROR] Failed to ingest {file_path.name}: {e}")
            raise

    print(f"[migration] ✓ RAG ingestion complete: {total_chunks} total chunks")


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
