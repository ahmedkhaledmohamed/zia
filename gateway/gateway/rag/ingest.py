import json, os, asyncio
from sqlalchemy import text
from gateway.db.session import engine
from gateway.model_router.router import ModelRouter

RECIPES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "recipes_seed.json")

async def run():
    router = ModelRouter()
    with engine.begin() as conn:
        # ensure vector extension
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    with open(RECIPES_PATH, "r") as f:
        docs = json.load(f)
    texts = [f"{d['title']}\n" + "\n".join(d.get('ingredients', [])) for d in docs]
    embs = await router.embed(texts)
    with engine.begin() as conn:
        # Clear existing recipes first
        conn.execute(text("DELETE FROM vectors WHERE kind = 'recipe'"))
        for d, e in zip(docs, embs):
            conn.execute(
                text("INSERT INTO vectors (kind, doc_id, embedding, meta) VALUES (:k,:id,:emb,:m)"),
                {"k":"recipe", "id": d["id"], "emb": f"[{','.join(map(str, e))}]", "m": json.dumps(d)}
            )
    print(f"Ingested {len(docs)} recipes.")

if __name__ == "__main__":
    asyncio.run(run())
