from sqlalchemy import text
from gateway.db.session import engine
from typing import List, Dict, Optional


def search_recipes(query_vec: list[float], k: int = 8) -> list[Dict]:
    """Search for recipes using vector similarity."""
    sql = """
    SELECT meta, (cast(embedding as vector) <-> cast(:q as vector)) AS dist
    FROM vectors
    WHERE kind='recipe'
    ORDER BY cast(embedding as vector) <-> cast(:q as vector)
    LIMIT :k
    """
    q = f"[{','.join(map(str, query_vec))}]"
    out = []
    with engine.begin() as conn:
        rows = conn.execute(text(sql), {"q": q, "k": k}).mappings()
        for r in rows:
            out.append({"meta": r["meta"], "distance": float(r["dist"])})
    return out


def search_knowledge(query_vec: list[float], k: int = 5, kind: Optional[str] = None) -> list[Dict]:
    """
    Search for parenting knowledge using vector similarity.

    Args:
        query_vec: Query embedding vector
        k: Number of results to return
        kind: Optional filter by content type (safety, discipline, routines, development, tips)

    Returns:
        List of matching knowledge chunks with metadata and distance
    """
    if kind:
        sql = """
        SELECT meta, (cast(embedding as vector) <-> cast(:q as vector)) AS dist
        FROM vectors
        WHERE kind = :kind
        ORDER BY cast(embedding as vector) <-> cast(:q as vector)
        LIMIT :k
        """
        params = {"q": f"[{','.join(map(str, query_vec))}]", "k": k, "kind": kind}
    else:
        # Search across all knowledge types (exclude recipes)
        sql = """
        SELECT meta, (cast(embedding as vector) <-> cast(:q as vector)) AS dist
        FROM vectors
        WHERE kind != 'recipe'
        ORDER BY cast(embedding as vector) <-> cast(:q as vector)
        LIMIT :k
        """
        params = {"q": f"[{','.join(map(str, query_vec))}]", "k": k}

    out = []
    with engine.begin() as conn:
        rows = conn.execute(text(sql), params).mappings()
        for r in rows:
            out.append({"meta": r["meta"], "distance": float(r["dist"])})
    return out


def search_all(query_vec: list[float], k: int = 10) -> list[Dict]:
    """
    Search across all content types (recipes + knowledge).

    Args:
        query_vec: Query embedding vector
        k: Number of results to return

    Returns:
        List of matching content with metadata and distance
    """
    sql = """
    SELECT meta, kind, (cast(embedding as vector) <-> cast(:q as vector)) AS dist
    FROM vectors
    ORDER BY cast(embedding as vector) <-> cast(:q as vector)
    LIMIT :k
    """
    q = f"[{','.join(map(str, query_vec))}]"
    out = []
    with engine.begin() as conn:
        rows = conn.execute(text(sql), {"q": q, "k": k}).mappings()
        for r in rows:
            out.append({"meta": r["meta"], "kind": r["kind"], "distance": float(r["dist"])})
    return out
