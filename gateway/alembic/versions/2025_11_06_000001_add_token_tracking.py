"""add token tracking to agent_runs

Revision ID: 2025_11_06_000001
Revises: 2025_11_04_000001
Create Date: 2025-11-06 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = "2025_11_06_000001"
down_revision = "2025_11_04_000001"
branch_labels = None
depends_on = None

def upgrade():
    # Add token tracking columns to agent_runs
    op.add_column("agent_runs", sa.Column("input_tokens", sa.Integer, server_default="0", nullable=False))
    op.add_column("agent_runs", sa.Column("output_tokens", sa.Integer, server_default="0", nullable=False))
    op.add_column("agent_runs", sa.Column("total_tokens", sa.Integer, server_default="0", nullable=False))

    # Add model info for better tracking
    op.add_column("agent_runs", sa.Column("models_used", sa.JSON, nullable=True))

def downgrade():
    op.drop_column("agent_runs", "models_used")
    op.drop_column("agent_runs", "total_tokens")
    op.drop_column("agent_runs", "output_tokens")
    op.drop_column("agent_runs", "input_tokens")
