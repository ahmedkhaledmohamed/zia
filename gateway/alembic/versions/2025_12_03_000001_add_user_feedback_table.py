"""Add enhanced user_feedback table for thumbs up/down with reason tags

Revision ID: 2025_12_03_000001
Revises: 2025_11_22_000001
Create Date: 2025-12-03

Adds user_feedback table with support for:
- thumbs_up/thumbs_down feedback types
- target_type (artifact, chat_response, assist_response)
- reason and reason_tags for collecting "why"
- context for storing response snippets
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '2025_12_03_000001'
down_revision = '2025_11_22_000001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'user_feedback',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('feedback_type', sa.String(50), nullable=False),  # 'thumbs_up', 'thumbs_down'
        sa.Column('target_type', sa.String(50), nullable=False),    # 'artifact', 'chat_response', 'assist_response'
        sa.Column('target_id', sa.Integer(), nullable=True),        # artifact_id if target_type='artifact'
        sa.Column('run_id', sa.Integer(), sa.ForeignKey('agent_runs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('intent', sa.String(50), nullable=True),          # 'meal_planning', 'routines', 'chores'
        sa.Column('reason', sa.String(500), nullable=True),         # Optional user explanation
        sa.Column('reason_tags', JSONB, nullable=True),             # ['too_long', 'not_relevant', 'loved_it']
        sa.Column('context', JSONB, nullable=True),                 # Additional context (prompt, response snippet)
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Indexes for efficient querying
    op.create_index('idx_user_feedback_user_id', 'user_feedback', ['user_id'])
    op.create_index('idx_user_feedback_target', 'user_feedback', ['target_type', 'target_id'])
    op.create_index('idx_user_feedback_intent', 'user_feedback', ['intent'])
    op.create_index('idx_user_feedback_type', 'user_feedback', ['feedback_type'])


def downgrade():
    op.drop_index('idx_user_feedback_type')
    op.drop_index('idx_user_feedback_intent')
    op.drop_index('idx_user_feedback_target')
    op.drop_index('idx_user_feedback_user_id')
    op.drop_table('user_feedback')
