"""Add referrals table for M9.3 referral program

Revision ID: 2026_04_05_000002
Revises: 2026_04_05_000001
Create Date: 2026-04-05
"""
from alembic import op
import sqlalchemy as sa

revision = '2026_04_05_000002'
down_revision = '2026_04_05_000001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'referrals',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('referrer_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('referral_code', sa.String(12), nullable=False, unique=True),
        sa.Column('referee_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('referrer_rewarded', sa.Boolean(), server_default='false'),
        sa.Column('referee_rewarded', sa.Boolean(), server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('redeemed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_referrals_referrer_user_id', 'referrals', ['referrer_user_id'])
    op.create_index('ix_referrals_referral_code', 'referrals', ['referral_code'])


def downgrade():
    op.drop_table('referrals')
