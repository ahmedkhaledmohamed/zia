"""Rename premium tier to pro in user_profiles.

M-PAY.4: Rename "premium" → "pro" in user_profiles.preferences.tier.
Existing premium users become pro users. The code treats "premium" as
an alias for "pro" in USAGE_TIERS, so this migration is safe to run
before or after the code deploy.

Revision ID: 2026_03_12_000001
Revises: 2026_03_10_000002
Create Date: 2026-03-12
"""

from alembic import op

# revision identifiers
revision = "2026_03_12_000001"
down_revision = "2026_03_10_000002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename "premium" → "pro" in user_profiles.preferences JSONB
    op.execute("""
        UPDATE user_profiles
        SET preferences = jsonb_set(preferences, '{tier}', '"pro"')
        WHERE preferences->>'tier' = 'premium'
    """)


def downgrade() -> None:
    # Rename "pro" → "premium" to revert
    op.execute("""
        UPDATE user_profiles
        SET preferences = jsonb_set(preferences, '{tier}', '"premium"')
        WHERE preferences->>'tier' = 'pro'
    """)
