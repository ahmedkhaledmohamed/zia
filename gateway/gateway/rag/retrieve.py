from sqlalchemy import text
from gateway.db.session import engine
from typing import List, Dict

def search_recipes(query_vec: list[float], k: int = 8) -> list[Dict]:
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
