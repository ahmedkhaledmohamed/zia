"""Add default adult to household on profile creation

Revision ID: 2025_11_22_000001
Revises: 2025_11_19_000001
Create Date: 2025-11-22

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '2025_11_22_000001'
down_revision = '2025_11_19_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Update touch_user_profile function to create default household with 1 adult
    op.execute("""
        CREATE OR REPLACE FUNCTION touch_user_profile(p_user_id BIGINT) RETURNS VOID AS $$
        BEGIN
          INSERT INTO user_profiles (user_id, household)
          VALUES (
            p_user_id,
            '{"adults": [{"name": "Me", "role": "parent"}], "kids": []}'::jsonb
          )
          ON CONFLICT (user_id) DO NOTHING;
        END;
        $$ LANGUAGE plpgsql;
    """)


def downgrade():
    # Revert to original touch_user_profile (empty household)
    op.execute("""
        CREATE OR REPLACE FUNCTION touch_user_profile(p_user_id BIGINT) RETURNS VOID AS $$
        BEGIN
          INSERT INTO user_profiles (user_id) VALUES (p_user_id)
          ON CONFLICT (user_id) DO NOTHING;
        END;
        $$ LANGUAGE plpgsql;
    """)
