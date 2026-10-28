"""Add device_tokens and notification_logs tables for push notifications

Revision ID: 2025_12_05_000001
Revises: 2025_12_04_000001
Create Date: 2025-12-05
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '2025_12_05_000001'
down_revision = '2025_12_04_000001'
branch_labels = None
depends_on = None


def upgrade():
    # Device tokens table - stores APNs/FCM tokens for push notifications
    op.create_table(
        'device_tokens',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('device_token', sa.String(512), nullable=False, unique=True),
        sa.Column('platform', sa.String(20), nullable=False, server_default='ios'),
        sa.Column('app_version', sa.String(20), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    op.create_index('idx_device_tokens_user_id', 'device_tokens', ['user_id'])
    op.create_index('idx_device_tokens_token', 'device_tokens', ['device_token'])
    op.create_index('idx_device_tokens_active', 'device_tokens', ['is_active'])

    # Notification logs table - tracks sent notifications for frequency limiting
    op.create_table(
        'notification_logs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('notification_id', sa.String(64), nullable=False),
        sa.Column('title', sa.String(200), nullable=True),
        sa.Column('body', sa.String(500), nullable=True),
        sa.Column('deep_link', sa.String(200), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('opened_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', JSONB, nullable=True),
    )

    op.create_index('idx_notification_logs_user_id', 'notification_logs', ['user_id'])
    op.create_index('idx_notification_logs_type', 'notification_logs', ['notification_type'])
    op.create_index('idx_notification_logs_sent_at', 'notification_logs', ['sent_at'])
    # Composite index for frequency limiting queries
    op.create_index(
        'idx_notification_logs_user_type_sent',
        'notification_logs',
        ['user_id', 'notification_type', 'sent_at']
    )


def downgrade():
    op.drop_index('idx_notification_logs_user_type_sent')
    op.drop_index('idx_notification_logs_sent_at')
    op.drop_index('idx_notification_logs_type')
    op.drop_index('idx_notification_logs_user_id')
    op.drop_table('notification_logs')

    op.drop_index('idx_device_tokens_active')
    op.drop_index('idx_device_tokens_token')
    op.drop_index('idx_device_tokens_user_id')
    op.drop_table('device_tokens')
