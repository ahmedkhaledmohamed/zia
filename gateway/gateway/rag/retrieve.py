"""
RAG retrieval helper using pgvector similarity search.
"""

import os
import psycopg
from typing import List, Dict, Any, Optional


def connect():
    """Get database connection."""
    dsn = os.getenv("DATABASE_URL")
    # Strip SQLAlchemy-style driver prefix if present
    if dsn and dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")
    return psycopg.connect(dsn, autocommit=True)


def search_by_embedding(
    query_emb: list[float],
    k: int = 5,
    domain: str | None = None
) -> list[dict]:
    """
    Search for similar documents using vector similarity.

    Args:
        query_emb: Query embedding vector
        k: Number of results to return
        domain: Optional domain filter (e.g., "meal_planning", "sleep")

    Returns:
        List of results with content, metadata, and distance
    """
    where = "TRUE"
    params: List[Any] = [query_emb, k]

    if domain:
        where = "meta->>'domain' = %s"
        params = [domain, query_emb, k]

    sql = f"""
        SELECT content, meta, (embedding <-> %s::vector) AS distance
        FROM rag_documents
        WHERE {where}
        ORDER BY embedding <-> %s::vector
        LIMIT %s
    """

    with connect().cursor() as cur:
        if domain:
            cur.execute(sql, (query_emb, domain, query_emb, k))
        else:
            cur.execute(sql, (query_emb, query_emb, k))
        rows = cur.fetchall()

    return [
        {
            "content": r[0],
            "meta": r[1],
            "distance": float(r[2])
        }
        for r in rows
    ]


# Backward compatibility functions for existing code
def search_recipes(query_emb: list[float], k: int = 5) -> list[dict]:
    """Search for recipes using vector similarity."""
    return search_by_embedding(query_emb, k=k, domain="meal_planning")


def search_knowledge(query_emb: list[float], k: int = 5, kind: str | None = None) -> list[dict]:
    """Search for parenting knowledge using vector similarity."""
    results = search_by_embedding(query_emb, k=k)

    # Filter by kind if specified
    if kind:
        results = [r for r in results if r.get("meta", {}).get("domain") == kind]

    # Add 'kind' field for compatibility
    for r in results:
        r["kind"] = r.get("meta", {}).get("domain", "general")

    return results


def search_all(query_emb: list[float], k: int = 10) -> list[dict]:
    """Search across all content using vector similarity."""
    results = search_by_embedding(query_emb, k=k)

    # Add 'kind' field for compatibility
    for r in results:
        r["kind"] = r.get("meta", {}).get("domain", "general")

    return results
