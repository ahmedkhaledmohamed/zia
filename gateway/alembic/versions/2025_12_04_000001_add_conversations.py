"""Add conversations and conversation_messages tables for multi-turn chat

Revision ID: 2025_12_04_000001
Revises: 2025_12_03_000003
Create Date: 2025-12-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '2025_12_04_000001'
down_revision = '2025_12_03_000003'
branch_labels = None
depends_on = None


def upgrade():
    # Conversations table - represents a chat session
    op.create_table(
        'conversations',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(200), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('message_count', sa.Integer(), server_default='0'),
        sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    op.create_index('idx_conversations_user_id', 'conversations', ['user_id'])
    op.create_index('idx_conversations_status', 'conversations', ['status'])
    op.create_index('idx_conversations_last_message', 'conversations', ['last_message_at'])

    # Messages table - individual messages in a conversation
    op.create_table(
        'conversation_messages',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('intent', sa.String(50), nullable=True),
        sa.Column('run_id', sa.Integer(), sa.ForeignKey('agent_runs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('artifact_id', sa.Integer(), sa.ForeignKey('ai_artifacts.id', ondelete='SET NULL'), nullable=True),
        sa.Column('metadata', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_index('idx_messages_conversation', 'conversation_messages', ['conversation_id'])
    op.create_index('idx_messages_user_id', 'conversation_messages', ['user_id'])
    op.create_index('idx_messages_created', 'conversation_messages', ['created_at'])


def downgrade():
    op.drop_index('idx_messages_created')
    op.drop_index('idx_messages_user_id')
    op.drop_index('idx_messages_conversation')
    op.drop_table('conversation_messages')

    op.drop_index('idx_conversations_last_message')
    op.drop_index('idx_conversations_status')
    op.drop_index('idx_conversations_user_id')
    op.drop_table('conversations')
