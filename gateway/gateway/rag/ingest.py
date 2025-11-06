import json, os, asyncio
from pathlib import Path
from sqlalchemy import text
from gateway.db.session import engine
from gateway.model_router.router import ModelRouter

BASE_DIR = os.path.dirname(__file__)
RECIPES_PATH = os.path.join(BASE_DIR, "..", "data", "recipes_seed.json")
SEED_DIR = os.path.join(BASE_DIR, "..", "data", "seed")


async def ingest_recipes(router: ModelRouter):
    """Ingest recipe data from JSON file."""
    with open(RECIPES_PATH, "r") as f:
        docs = json.load(f)
    texts = [f"{d['title']}\n" + "\n".join(d.get('ingredients', [])) for d in docs]
    embs = await router.embed(texts)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM vectors WHERE kind = 'recipe'"))
        for d, e in zip(docs, embs):
            conn.execute(
                text("INSERT INTO vectors (kind, doc_id, embedding, meta) VALUES (:k,:id,:emb,:m)"),
                {"k": "recipe", "id": d["id"], "emb": f"[{','.join(map(str, e))}]", "m": json.dumps(d)}
            )
    print(f"✅ Ingested {len(docs)} recipes")
    return len(docs)


async def ingest_knowledge(router: ModelRouter):
    """Ingest parenting knowledge from markdown files in data/seed/."""
    if not os.path.exists(SEED_DIR):
        print(f"⚠️  Seed directory not found: {SEED_DIR}")
        return 0

    # Find all markdown files in seed directory
    seed_path = Path(SEED_DIR)
    md_files = list(seed_path.rglob("*.md"))

    if not md_files:
        print(f"⚠️  No markdown files found in {SEED_DIR}")
        return 0

    total_ingested = 0

    for md_file in md_files:
        # Determine content kind from directory structure
        # e.g., data/seed/safety/choking-hazards.md -> kind="safety"
        relative_path = md_file.relative_to(seed_path)
        kind = relative_path.parts[0] if len(relative_path.parts) > 1 else "general"

        # Read markdown content
        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Create document ID from filename
        doc_id = md_file.stem  # filename without extension

        # Split content into chunks (simple: split by headers or paragraphs)
        chunks = chunk_markdown(content, max_chunk_size=1000)

        if not chunks:
            continue

        # Embed all chunks
        embs = await router.embed(chunks)

        # Store each chunk
        with engine.begin() as conn:
            for idx, (chunk, emb) in enumerate(zip(chunks, embs)):
                chunk_id = f"{doc_id}-chunk{idx}"
                meta = {
                    "doc_id": doc_id,
                    "chunk_index": idx,
                    "title": extract_title(content),
                    "kind": kind,
                    "file": str(relative_path),
                    "text": chunk[:500]  # Store preview in metadata
                }
                conn.execute(
                    text("INSERT INTO vectors (kind, doc_id, embedding, meta) VALUES (:k,:id,:emb,:m)"),
                    {"k": kind, "id": chunk_id, "emb": f"[{','.join(map(str, emb))}]", "m": json.dumps(meta)}
                )

        total_ingested += len(chunks)
        print(f"  📄 {relative_path}: {len(chunks)} chunks")

    print(f"✅ Ingested {total_ingested} knowledge chunks from {len(md_files)} files")
    return total_ingested


def chunk_markdown(content: str, max_chunk_size: int = 1000) -> list[str]:
    """
    Split markdown content into chunks.
    Simple strategy: split by double newlines, combine until max size.
    """
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= max_chunk_size:
            current_chunk += para + "\n\n"
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = para + "\n\n"

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def extract_title(content: str) -> str:
    """Extract title from markdown (first # heading)."""
    lines = content.split("\n")
    for line in lines:
        if line.startswith("# "):
            return line[2:].strip()
    return "Untitled"


async def run():
    """Main ingestion pipeline: recipes + parenting knowledge."""
    router = ModelRouter()

    # Ensure vector extension exists
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))

    print("🚀 Starting RAG ingestion...")
    print()

    # Ingest recipes
    print("📚 Ingesting recipes...")
    recipes_count = await ingest_recipes(router)

    print()

    # Ingest parenting knowledge
    print("📚 Ingesting parenting knowledge...")
    knowledge_count = await ingest_knowledge(router)

    print()
    print(f"✅ Ingestion complete!")
    print(f"   - {recipes_count} recipes")
    print(f"   - {knowledge_count} knowledge chunks")
    print(f"   - Total: {recipes_count + knowledge_count} embeddings")


if __name__ == "__main__":
    asyncio.run(run())
