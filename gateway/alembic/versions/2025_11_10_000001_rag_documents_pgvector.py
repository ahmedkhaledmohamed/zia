"""RAG documents table with pgvector

Revision ID: 2025_11_10_000001
Revises: 2025_11_06_000002
Create Date: 2025-11-10

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2025_11_10_000001'
down_revision = '2025_11_06_000002'
branch_labels = None
depends_on = None


def upgrade():
    # Ensure pgvector extension is enabled
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # Create rag_documents table
    op.create_table(
        'rag_documents',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('doc_id', sa.Text(), nullable=False),
        sa.Column('chunk_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('meta', postgresql.JSONB(), nullable=False, server_default='{}'),
    )

    # Add pgvector column using raw SQL (3072 dimensions for text-embedding-3-large)
    # This needs to be done with raw SQL because SQLAlchemy doesn't have native vector type support
    op.execute("ALTER TABLE rag_documents ADD COLUMN embedding vector(3072);")

    # Create unique index for idempotent re-ingestion
    op.create_index(
        'ux_rag_doc_chunk',
        'rag_documents',
        ['doc_id', 'chunk_id'],
        unique=True
    )

    # Create GIN index for JSONB metadata queries
    op.create_index(
        'idx_rag_meta_gin',
        'rag_documents',
        ['meta'],
        postgresql_using='gin'
    )

    # NOTE: Index creation skipped due to pgvector version limitation
    # Both IVFFLAT and HNSW have 2000 dimension limit in pgvector < 0.5.0
    # text-embedding-3-large uses 3072 dimensions
    #
    # To add index after upgrading pgvector or using smaller embeddings:
    # CREATE INDEX rag_documents_embedding_hnsw ON rag_documents
    # USING hnsw (embedding vector_l2_ops) WITH (m = 16, ef_construction = 64);
    #
    # For now, queries will use sequential scan (acceptable for moderate data volumes)


def downgrade():
    # No vector index to drop (skipped in upgrade due to dimension limit)
    op.drop_index('idx_rag_meta_gin', 'rag_documents')
    op.drop_index('ux_rag_doc_chunk', 'rag_documents')
    op.drop_table('rag_documents')
    # Keep pgvector extension in place as it may be used by other tables
