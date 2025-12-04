"""Add routine_runs table for tracking routine executions

Revision ID: 2025_12_03_000002
Revises: 2025_12_03_000001
Create Date: 2025-12-03
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '2025_12_03_000002'
down_revision = '2025_12_03_000001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'routine_runs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('artifact_id', sa.Integer(), sa.ForeignKey('ai_artifacts.id', ondelete='SET NULL'), nullable=True),
        sa.Column('routine_type', sa.String(50), nullable=False),  # 'bedtime', 'morning', 'nap'
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='in_progress'),  # 'in_progress', 'completed', 'abandoned'
        sa.Column('steps_completed', sa.Integer(), server_default='0'),
        sa.Column('total_steps', sa.Integer(), nullable=False),
        sa.Column('step_times', JSONB, nullable=True),  # [{step_order, started_at, completed_at, skipped}]
        sa.Column('notes', sa.String(500), nullable=True),
        sa.Column('rating', sa.Integer(), nullable=True),  # 1-5 star rating
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_index('idx_routine_runs_user_id', 'routine_runs', ['user_id'])
    op.create_index('idx_routine_runs_artifact_id', 'routine_runs', ['artifact_id'])
    op.create_index('idx_routine_runs_status', 'routine_runs', ['status'])
    op.create_index('idx_routine_runs_started_at', 'routine_runs', ['started_at'])


def downgrade():
    op.drop_index('idx_routine_runs_started_at')
    op.drop_index('idx_routine_runs_status')
    op.drop_index('idx_routine_runs_artifact_id')
    op.drop_index('idx_routine_runs_user_id')
    op.drop_table('routine_runs')
