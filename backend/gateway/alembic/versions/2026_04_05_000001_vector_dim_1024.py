"""Shrink rag_documents embedding dimension from 3072 to 1024.

Switching from OpenAI text-embedding-3-large (3072d) to an OSS
embedding model (1024d). Existing vectors are incompatible so we
truncate first.  With 1024 dimensions we can now create an HNSW
index for faster similarity search.

Revision ID: 2026_04_05_000001
Revises: 2026_03_12_000001
Create Date: 2026-04-05
"""

from alembic import op

# revision identifiers
revision = "2026_04_05_000001"
down_revision = "2026_03_12_000001"
branch_labels = None
depends_on = None


def upgrade():
    # Existing embeddings are 3072-d; they're incompatible with 1024-d.
    op.execute("DELETE FROM rag_documents")
    op.execute("ALTER TABLE rag_documents ALTER COLUMN embedding TYPE vector(1024)")

    # 1024 dims is within pgvector's HNSW limit — create index now.
    op.execute(
        "CREATE INDEX IF NOT EXISTS rag_documents_embedding_hnsw "
        "ON rag_documents USING hnsw (embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64)"
    )


def downgrade():
    op.execute("DROP INDEX IF EXISTS rag_documents_embedding_hnsw")
    op.execute("DELETE FROM rag_documents")
    op.execute("ALTER TABLE rag_documents ALTER COLUMN embedding TYPE vector(3072)")
