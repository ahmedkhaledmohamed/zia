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

    max_distance = float(os.getenv("RAG_MAX_DISTANCE", "0.8"))
    results = [
        {
            "content": r[0],
            "meta": r[1],
            "distance": float(r[2])
        }
        for r in rows
    ]
    results = [r for r in results if r["distance"] < max_distance]
    return results


def _filter_excluded_ingredients(
    results: list[dict],
    exclude_ingredients: list[str] | None = None,
) -> list[dict]:
    """
    Filter out recipes containing any of the excluded ingredients.

    Checks both the content text and the metadata ingredients list.
    """
    if not exclude_ingredients:
        return results

    excluded_lower = [e.lower() for e in exclude_ingredients]
    filtered = []
    for r in results:
        content_lower = r.get("content", "").lower()
        meta_ingredients = [
            i.lower() for i in r.get("meta", {}).get("ingredients", [])
        ]
        has_excluded = False
        for exc in excluded_lower:
            if exc in content_lower:
                has_excluded = True
                break
            if any(exc in ing for ing in meta_ingredients):
                has_excluded = True
                break
        if not has_excluded:
            filtered.append(r)
    return filtered


def _ensure_cuisine_diversity(
    results: list[dict],
    max_per_cuisine: int = 2,
) -> list[dict]:
    """
    Ensure no more than max_per_cuisine results from the same cuisine.

    Replaces extras with the next-best result from a different cuisine.
    """
    cuisine_counts: dict[str, int] = {}
    diverse: list[dict] = []
    overflow: list[dict] = []

    for r in results:
        cuisine = r.get("meta", {}).get("cuisine", "unknown")
        count = cuisine_counts.get(cuisine, 0)
        if count < max_per_cuisine:
            diverse.append(r)
            cuisine_counts[cuisine] = count + 1
        else:
            overflow.append(r)

    return diverse


# Backward compatibility functions for existing code
def search_recipes(
    query_emb: list[float],
    k: int = 5,
    exclude_ingredients: list[str] | None = None,
) -> list[dict]:
    """
    Search for recipes using vector similarity.

    Supports post-retrieval dietary filtering (exclude_ingredients) and
    cuisine diversity (max 2 per cuisine).
    """
    # Fetch extra results to account for filtering
    fetch_k = k * 3 if exclude_ingredients else k * 2
    raw = search_by_embedding(query_emb, k=fetch_k, domain="meal_planning")

    # Filter excluded ingredients (e.g. allergies)
    filtered = _filter_excluded_ingredients(raw, exclude_ingredients)

    # Ensure cuisine diversity
    diverse = _ensure_cuisine_diversity(filtered, max_per_cuisine=2)

    return diverse[:k]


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
