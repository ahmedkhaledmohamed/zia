"""Add grocery_sessions table for tracking shopping trips

Revision ID: 2025_12_03_000003
Revises: 2025_12_03_000002
Create Date: 2025-12-03
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '2025_12_03_000003'
down_revision = '2025_12_03_000002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'grocery_sessions',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('artifact_id', sa.Integer(), sa.ForeignKey('ai_artifacts.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='in_progress'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('items', JSONB, nullable=False),
        sa.Column('items_total', sa.Integer(), nullable=False),
        sa.Column('items_checked', sa.Integer(), server_default='0'),
        sa.Column('auto_add_to_pantry', sa.Boolean(), server_default='true'),
        sa.Column('store_name', sa.String(100), nullable=True),
        sa.Column('notes', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_index('idx_grocery_sessions_user_id', 'grocery_sessions', ['user_id'])
    op.create_index('idx_grocery_sessions_status', 'grocery_sessions', ['status'])
    op.create_index('idx_grocery_sessions_artifact_id', 'grocery_sessions', ['artifact_id'])


def downgrade():
    op.drop_index('idx_grocery_sessions_artifact_id')
    op.drop_index('idx_grocery_sessions_status')
    op.drop_index('idx_grocery_sessions_user_id')
    op.drop_table('grocery_sessions')
