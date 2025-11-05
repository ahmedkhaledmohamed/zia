"""create users and application tables

Revision ID: 2025_11_04_000001
Revises: 2025_11_03_000003
Create Date: 2025-11-04

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "2025_11_04_000001"
down_revision = "2025_11_03_000003"
branch_labels = None
depends_on = None

def upgrade():
    # Check if users table already exists (from previous migration attempt)
    from sqlalchemy import inspect
    from alembic import context
    conn = context.get_bind()
    inspector = inspect(conn)

    if "users" in inspector.get_table_names():
        # Tables already exist, skip creation
        return

    # Otherwise, create all tables
    # Users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("apple_sub", sa.String(128), unique=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_users_apple_sub", "users", ["apple_sub"])

    # Households table
    op.create_table(
        "households",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("prefs", sa.JSON, nullable=False),
    )

    # Agent runs table
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("graph", sa.String(64), nullable=False),
        sa.Column("state", sa.JSON, nullable=False),
        sa.Column("cost_cents", sa.Integer, default=0, nullable=False),
        sa.Column("duration_ms", sa.Integer, default=0, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # Feedback table
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("run_id", sa.Integer, nullable=True),
        sa.Column("signal", sa.String(16), nullable=False),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("payload", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # Run metrics table
    op.create_table(
        "run_metrics",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("run_id", sa.Integer, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        sa.Column("cost_cents", sa.Integer, nullable=False),
        sa.Column("model_meta", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

def downgrade():
    op.drop_table("run_metrics")
    op.drop_table("feedback")
    op.drop_table("agent_runs")
    op.drop_table("households")
    op.drop_index("ix_users_apple_sub", table_name="users")
    op.drop_table("users")
