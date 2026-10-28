"""pgtrgm idx

Revision ID: 2025_11_03_000002
Revises: 2025_11_03_000001
Create Date: 2025-11-03

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic
revision: str = '2025_11_03_000002'
down_revision: Union[str, None] = '2025_11_03_000001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pg_trgm extension for fuzzy text search
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")

    # Create GIN index on vectors.meta->>'title' for fuzzy search
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_vectors_meta_title_trgm
        ON vectors USING gin ((meta->>'title') gin_trgm_ops)
        WHERE kind = 'recipe';
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_vectors_meta_title_trgm;")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm;")
