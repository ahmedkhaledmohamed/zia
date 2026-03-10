"""add google_id and email to users table

Revision ID: 2026_03_10_000002
Revises: 2026_03_10_000001
Create Date: 2026-03-10

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "2026_03_10_000002"
down_revision = "2026_03_10_000001"
branch_labels = None
depends_on = None


def upgrade():
    # Add google_id column (nullable, unique)
    op.add_column("users", sa.Column("google_id", sa.String(128), nullable=True))
    op.create_unique_constraint("uq_users_google_id", "users", ["google_id"])
    op.create_index("ix_users_google_id", "users", ["google_id"])

    # Add email column (nullable, for cross-platform user matching)
    op.add_column("users", sa.Column("email", sa.String(256), nullable=True))

    # Make apple_sub nullable (Google-only users won't have it)
    op.alter_column("users", "apple_sub", nullable=True)


def downgrade():
    op.alter_column("users", "apple_sub", nullable=False)
    op.drop_column("users", "email")
    op.drop_index("ix_users_google_id", table_name="users")
    op.drop_constraint("uq_users_google_id", "users", type_="unique")
    op.drop_column("users", "google_id")
