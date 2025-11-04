"""init vectors

Revision ID: 2025_11_03_000001
Revises:
Create Date: 2025-11-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "2025_11_03_000001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    # vectors table
    op.create_table(
        "vectors",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kind", sa.String(length=32), nullable=False),  # e.g., 'recipe','memory'
        sa.Column("doc_id", sa.String(length=128), nullable=False),
        sa.Column("embedding", sa.Text, nullable=False),  # Will store as vector type via SQL
        sa.Column("meta", sa.JSON, nullable=True),
    )
    op.create_index("ix_vectors_kind_doc", "vectors", ["kind","doc_id"])

def downgrade():
    op.drop_index("ix_vectors_kind_doc", table_name="vectors")
    op.drop_table("vectors")
    # keep extension in place
