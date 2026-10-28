"""Add dismissed_suggestions table for tracking user dismissals

Revision ID: 2025_12_10_000001
Revises: 2025_12_05_000001
Create Date: 2025-12-10
"""
from alembic import op
import sqlalchemy as sa

revision = '2025_12_10_000001'
down_revision = '2025_12_05_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Table to track dismissed suggestions so they don't reappear
    op.create_table(
        'dismissed_suggestions',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('suggestion_id', sa.String(255), nullable=False),
        sa.Column('dismissed_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Create unique constraint to prevent duplicate dismissals
    op.create_unique_constraint(
        'uq_user_suggestion',
        'dismissed_suggestions',
        ['user_id', 'suggestion_id']
    )

    op.create_index('ix_dismissed_suggestions_user_id', 'dismissed_suggestions', ['user_id'])


def downgrade():
    op.drop_index('ix_dismissed_suggestions_user_id')
    op.drop_constraint('uq_user_suggestion', 'dismissed_suggestions')
    op.drop_table('dismissed_suggestions')
