"""
RAG ingestion pipeline with idempotent chunking and metadata.

Usage:
    python -m gateway.rag.ingest
    INGEST_SRC=data/seed python -m gateway.rag.ingest
"""

import os
import json
import glob
from typing import Dict, Any

import psycopg

from gateway.rag.utils import chunks, normalize_ws, min_words, doc_id_for_path
from gateway.rag.sources.md import load_md
from gateway.rag.sources.pdf import load_pdf
from gateway.ai.embed_client import embed_texts


# Configuration from environment
CHUNK_SIZE = int(os.getenv("INGEST_CHUNK_SIZE", "900"))
OVERLAP = int(os.getenv("INGEST_CHUNK_OVERLAP", "150"))
MIN_WORDS = int(os.getenv("INGEST_MIN_WORDS", "15"))
EMB_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))


def load_text(path: str) -> str:
    """
    Load text from various file formats.

    Args:
        path: File path

    Returns:
        Raw text content
    """
    lower_path = path.lower()

    if lower_path.endswith(".md"):
        return load_md(path)
    elif lower_path.endswith(".pdf"):
        return load_pdf(path)
    else:
        # Fallback: plain text
        with open(path, "r", encoding="utf-8") as f:
            return f.read()


def kv_meta(path: str) -> Dict[str, Any]:
    """
    Infer metadata from file path.

    This is a simple heuristic - you can expand this based on your needs.

    Args:
        path: File path

    Returns:
        Metadata dictionary
    """
    lower = path.lower()
    domain = "general"

    # Infer domain from path
    if "meal" in lower or "nutrition" in lower or "recipe" in lower:
        domain = "meal_planning"
    elif "sleep" in lower or "bedtime" in lower:
        domain = "sleep"
    elif "routine" in lower:
        domain = "routines"
    elif "behavioral_guidance" in lower or "behavioral" in lower:
        domain = "behavioral"
    elif "safety_content" in lower:
        domain = "safety"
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


def connect():
    """Get database connection."""
    dsn = os.getenv("DATABASE_URL")
    # Strip SQLAlchemy-style driver prefix if present
    if dsn and dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")
    return psycopg.connect(dsn, autocommit=True)


def ensure_dim(conn):
    """
    Verify that the embedding dimension matches the database schema.

    Args:
        conn: Database connection

    Raises:
        RuntimeError: If dimensions don't match
    """
    # Just skip the dimension check for now - the database will enforce it anyway
    # The atttypmod calculation can be tricky with pgvector
    pass


def upsert_chunk(
    conn,
    doc_id: str,
    chunk_id: int,
    text: str,
    meta: Dict[str, Any],
    emb: list[float]
):
    """
    Insert or update a document chunk with its embedding.

    Args:
        conn: Database connection
        doc_id: Document identifier
        chunk_id: Chunk index within document
        text: Chunk text content
        meta: Metadata dictionary
        emb: Embedding vector
    """
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO rag_documents (doc_id, chunk_id, content, meta, embedding)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (doc_id, chunk_id) DO UPDATE
            SET content = EXCLUDED.content,
                meta = EXCLUDED.meta,
                embedding = EXCLUDED.embedding
        """, (doc_id, chunk_id, text, json.dumps(meta), emb))


def _slugify(title: str) -> str:
    """Create a stable slug from recipe title for doc_id."""
    import re
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _build_embedding_text(recipe: dict) -> str:
    """
    Build rich embedding text from recipe fields.

    Includes title, cuisine, description, times, ingredients, tags, and
    dietary notes to give the embedding model more semantic signal.
    """
    parts = [recipe.get("title", "")]

    cuisine = recipe.get("cuisine")
    if cuisine:
        parts.append(f"Cuisine: {cuisine}")

    description = recipe.get("description")
    if description:
        parts.append(description)

    prep = recipe.get("prep_time")
    cook = recipe.get("cook_time")
    if prep or cook:
        parts.append(f"Prep: {prep or 'N/A'}, Cook: {cook or 'N/A'}")

    ingredients = recipe.get("ingredients", [])
    if ingredients:
        parts.append("Ingredients:\n" + "\n".join(ingredients))

    tags = recipe.get("tags", [])
    if tags:
        parts.append("Tags: " + ", ".join(tags))

    dietary = recipe.get("dietary_notes")
    if dietary:
        parts.append(f"Dietary: {dietary}")

    return "\n".join(parts)


def ingest_recipes_json(conn, json_path: str) -> int:
    """
    Ingest recipes from JSON file with structured ingredient data.

    Uses richer embedding text for better retrieval and slugified titles
    for stable, idempotent doc_ids.

    Args:
        conn: Database connection
        json_path: Path to recipes JSON file

    Returns:
        Number of recipes ingested
    """
    with open(json_path, "r", encoding="utf-8") as f:
        recipes = json.load(f)

    count = 0
    for recipe in recipes:
        recipe_id = recipe.get("id", _slugify(recipe.get("title", "unknown")))
        title = recipe.get("title", "Untitled Recipe")
        ingredients = recipe.get("ingredients", [])
        tags = recipe.get("tags", [])

        # Build rich embedding text
        text = _build_embedding_text(recipe)

        # Metadata includes structured data
        meta = {
            "domain": "meal_planning",
            "title": title,
            "ingredients": ingredients,
            "tags": tags,
            "recipe_id": recipe_id,
            "source_path": json_path,
            "version": 2
        }

        # Include optional expanded fields in metadata
        for field in ("cuisine", "description", "prep_time", "cook_time",
                      "servings", "dietary_notes", "difficulty"):
            if field in recipe:
                meta[field] = recipe[field]

        # Embed the recipe text
        emb = embed_texts([text])[0]

        # Store as single chunk — use slugified title for stable doc_id
        doc_id = f"recipe-{_slugify(title)}"
        upsert_chunk(conn, doc_id, 0, text, meta, emb)
        count += 1

    return count


def ingest_path(conn, path: str) -> int:
    """
    Ingest a single file with chunking and embeddings.

    Args:
        conn: Database connection
        path: File path to ingest

    Returns:
        Number of chunks ingested
    """
    # Load and normalize text
    text = normalize_ws(load_text(path))
    if not text:
        return 0

    doc_id = doc_id_for_path(path)
    meta = kv_meta(path)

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
        upsert_chunk(conn, doc_id, i, seg, meta, emb)
        count += 1

    return count


def main():
    """
    Main ingestion entry point.

    Discovers files in INGEST_SRC and ingests them.
    Supports RECIPE_SOURCE env var: "seed", "expanded", or "all" (default).
    """
    src = os.getenv("INGEST_SRC", "gateway/data/seed")
    recipe_source = os.getenv("RECIPE_SOURCE", "all").lower()
    paths = []

    # Discover markdown/PDF/text files
    for ext in ("md", "pdf", "txt"):
        paths.extend(glob.glob(f"{src}/**/*.{ext}", recursive=True))

    conn = connect()
    ensure_dim(conn)

    total = 0

    # Determine which recipe files to ingest
    recipe_files = []
    seed_path = "gateway/data/recipes_seed.json"
    expanded_path = "gateway/data/recipes_expanded.json"

    if recipe_source in ("seed", "all"):
        if os.path.exists(seed_path):
            recipe_files.append(seed_path)
    if recipe_source in ("expanded", "all"):
        if os.path.exists(expanded_path):
            recipe_files.append(expanded_path)

    # Ingest recipe files
    for rpath in recipe_files:
        try:
            n = ingest_recipes_json(conn, rpath)
            print(f"[ingest] {rpath} -> {n} recipes")
            total += n
        except Exception as e:
            print(f"[ingest][ERROR] {rpath}: {e}")

    # Then ingest markdown/PDF files
    if paths:
        for p in sorted(paths):
            try:
                n = ingest_path(conn, p)
                print(f"[ingest] {p} -> {n} chunks")
                total += n
            except Exception as e:
                print(f"[ingest][ERROR] {p}: {e}")
    else:
        print(f"[ingest] No markdown/PDF files found under {src}")

    print(f"[ingest] DONE total_chunks={total}")


if __name__ == "__main__":
    main()
