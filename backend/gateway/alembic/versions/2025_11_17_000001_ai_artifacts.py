"""AI artifacts for saving meal plans and routines

Revision ID: 2025_11_17_000001
Revises: 2025_11_11_000001
Create Date: 2025-11-17

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2025_11_17_000001'
down_revision = '2025_11_11_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Check if ai_artifacts table exists before creating (idempotent)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = inspector.get_table_names()

    if 'ai_artifacts' not in existing_tables:
        # AI artifacts table for storing meal plans, routines, etc.
        op.create_table(
            'ai_artifacts',
            sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.BigInteger(), nullable=False),
            sa.Column('artifact_type', sa.String(length=32), nullable=False),
            sa.Column('title', sa.String(length=256), nullable=False),
            sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

        # Indexes for efficient querying
        op.create_index('idx_artifacts_user', 'ai_artifacts', ['user_id'])
        op.create_index('idx_artifacts_type', 'ai_artifacts', ['artifact_type'])
        op.create_index('idx_artifacts_user_type', 'ai_artifacts', ['user_id', 'artifact_type'])
        op.create_index('idx_artifacts_created', 'ai_artifacts', ['created_at'])


def downgrade():
    op.drop_index('idx_artifacts_created', table_name='ai_artifacts')
    op.drop_index('idx_artifacts_user_type', table_name='ai_artifacts')
    op.drop_index('idx_artifacts_type', table_name='ai_artifacts')
    op.drop_index('idx_artifacts_user', table_name='ai_artifacts')
    op.drop_table('ai_artifacts')
