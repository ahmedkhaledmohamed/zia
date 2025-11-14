"""User profiles and memories for personalization

Revision ID: 2025_11_11_000001
Revises: 2025_11_10_000001
Create Date: 2025-11-11

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2025_11_11_000001'
down_revision = '2025_11_10_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Check if user_profiles table exists before creating
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = inspector.get_table_names()

    if 'user_profiles' not in existing_tables:
        # User profiles table
        op.create_table(
            'user_profiles',
            sa.Column('user_id', sa.BigInteger(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('consent_ai', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('consent_analytics', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('household', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column('pantry', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column('schedule', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column('preferences', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.PrimaryKeyConstraint('user_id')
        )

    if 'user_memories' not in existing_tables:
        # User memories table
        op.create_table(
            'user_memories',
            sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.BigInteger(), nullable=False),
            sa.Column('kind', sa.Text(), nullable=False),
            sa.Column('key', sa.Text(), nullable=True),
            sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['user_profiles.user_id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )

        # Indexes for user_memories (only if table was just created)
        op.create_index('idx_mem_user', 'user_memories', ['user_id'])
        op.create_index('idx_mem_kind', 'user_memories', ['kind'])
        op.create_index('idx_mem_key', 'user_memories', ['key'])
        op.create_index('idx_mem_exp', 'user_memories', ['expires_at'])

        # Add unique constraint for upsert by key
        op.create_unique_constraint('uq_user_memory_key', 'user_memories', ['user_id', 'key'])

    # Create helper function for touch_user_profile (CREATE OR REPLACE is idempotent)
    op.execute("""
        CREATE OR REPLACE FUNCTION touch_user_profile(p_user_id BIGINT) RETURNS VOID AS $$
        BEGIN
          INSERT INTO user_profiles (user_id) VALUES (p_user_id)
          ON CONFLICT (user_id) DO NOTHING;
        END;
        $$ LANGUAGE plpgsql;
    """)


def downgrade():
    op.execute("DROP FUNCTION IF EXISTS touch_user_profile(BIGINT);")
    op.drop_index('idx_mem_exp', table_name='user_memories')
    op.drop_index('idx_mem_key', table_name='user_memories')
    op.drop_index('idx_mem_kind', table_name='user_memories')
    op.drop_index('idx_mem_user', table_name='user_memories')
    op.drop_constraint('uq_user_memory_key', 'user_memories', type_='unique')
    op.drop_table('user_memories')
    op.drop_table('user_profiles')
