"""Add online eval results table

Revision ID: 2025_11_06_000002
Revises: 2025_11_06_000001
Create Date: 2025-11-06

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2025_11_06_000002'
down_revision = '2025_11_06_000001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'eval_results_online',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('case_type', sa.String(), nullable=False),
        sa.Column('prompt', sa.String(), nullable=False),
        sa.Column('answer', sa.String(), nullable=False),
        sa.Column('model_plan', sa.String(), nullable=True),
        sa.Column('model_syn', sa.String(), nullable=True),
        sa.Column('latency_ms', sa.Integer(), nullable=True),
        sa.Column('tokens_prompt', sa.Integer(), nullable=True),
        sa.Column('tokens_completion', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Float(), nullable=True),
        sa.Column('scores', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    # Add index on user_id for faster queries
    op.create_index('ix_eval_results_online_user_id', 'eval_results_online', ['user_id'])

    # Add index on created_at for time-based queries
    op.create_index('ix_eval_results_online_created_at', 'eval_results_online', ['created_at'])


def downgrade():
    op.drop_index('ix_eval_results_online_created_at', 'eval_results_online')
    op.drop_index('ix_eval_results_online_user_id', 'eval_results_online')
    op.drop_table('eval_results_online')
