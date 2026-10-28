"""feedback and run metrics

Revision ID: 2025_11_03_000003
Revises: 2025_11_03_000002
Create Date: 2025-11-03 22:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = "2025_11_03_000003"
down_revision = "2025_11_03_000002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("run_id", sa.Integer, nullable=True),
        sa.Column("signal", sa.String(16), nullable=False),  # "up","down","edit"
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("payload", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "run_metrics",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("run_id", sa.Integer, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        sa.Column("cost_cents", sa.Integer, nullable=False),
        sa.Column("model_meta", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

def downgrade():
    op.drop_table("run_metrics")
    op.drop_table("feedback")
