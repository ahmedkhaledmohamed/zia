"""Add household_members, household_invites tables and household_updated_at column

Revision ID: 2026_03_10_000001
Revises: 2025_12_10_000001
Create Date: 2026-03-10
"""
from alembic import op
import sqlalchemy as sa

revision = '2026_03_10_000001'
down_revision = '2025_12_10_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Household members — links users to shared households
    op.create_table(
        'household_members',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('household_id', sa.Integer(), sa.ForeignKey('households.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, server_default='member'),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_unique_constraint('uq_household_members_hh_user', 'household_members', ['household_id', 'user_id'])
    op.create_index('ix_household_members_user_id', 'household_members', ['user_id'])
    op.create_index('ix_household_members_household_id', 'household_members', ['household_id'])

    # Household invites — shareable invite codes
    op.create_table(
        'household_invites',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('household_id', sa.Integer(), sa.ForeignKey('households.id', ondelete='CASCADE'), nullable=False),
        sa.Column('invite_code', sa.String(8), nullable=False, unique=True),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('accepted_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_household_invites_code', 'household_invites', ['invite_code'])

    # Add updated_at to households for polling-based sync
    op.add_column('households', sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()))

    # Backfill existing users as owners of their own household
    op.execute("""
        INSERT INTO household_members (household_id, user_id, role)
        SELECT id, user_id, 'owner'
        FROM households
        ON CONFLICT DO NOTHING
    """)


def downgrade():
    op.drop_table('household_invites')
    op.drop_table('household_members')
    op.drop_column('households', 'updated_at')
