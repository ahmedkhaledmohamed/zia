"""Conversation storage layer.

Manages multi-turn chat conversations and message history.
"""
import os
import json
import psycopg
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


# Configuration
MAX_CONTEXT_MESSAGES = 10  # How many messages to include in context
MAX_CONTEXT_TOKENS = 2000  # Approximate token limit for context
STALE_HOURS = 2  # Hours after which a conversation is considered stale


def conn():
    """Get database connection."""
    dsn = os.getenv("DATABASE_URL")
    if dsn and dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")
    return psycopg.connect(dsn, autocommit=True)


def create_conversation(user_id: int, title: Optional[str] = None) -> int:
    """
    Create a new conversation.

    Returns the conversation ID.
    """
    with conn().cursor() as cur:
        cur.execute(
            """
            INSERT INTO conversations (user_id, title, status, message_count)
            VALUES (%s, %s, 'active', 0)
            RETURNING id
            """,
            (user_id, title)
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_conversation(conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    """Get a conversation by ID."""
    with conn().cursor() as cur:
        cur.execute(
            """
            SELECT id, title, status, message_count, last_message_at, metadata, created_at
            FROM conversations
            WHERE id = %s AND user_id = %s
            """,
            (conversation_id, user_id)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "title": row[1],
        "status": row[2],
        "message_count": row[3],
        "last_message_at": row[4].isoformat() if row[4] else None,
        "metadata": row[5] or {},
        "created_at": row[6].isoformat() if row[6] else None,
    }


def get_or_create_active_conversation(user_id: int) -> Dict[str, Any]:
    """
    Get the user's most recent active conversation, or create a new one.

    A conversation is considered "stale" if no messages for > STALE_HOURS hours.
    In that case, create a new conversation.
    """
    with conn().cursor() as cur:
        # Find most recent active conversation
        cur.execute(
            """
            SELECT id, title, status, message_count, last_message_at, metadata, created_at
            FROM conversations
            WHERE user_id = %s AND status = 'active'
            ORDER BY last_message_at DESC NULLS LAST
            LIMIT 1
            """,
            (user_id,)
        )
        row = cur.fetchone()

    if row:
        last_message = row[4]

        # Check if conversation is stale (>STALE_HOURS hours since last message)
        if last_message:
            hours_since = (datetime.now(timezone.utc) - last_message).total_seconds() / 3600
            if hours_since > STALE_HOURS:
                # Archive old conversation and create new one
                archive_conversation(row[0], user_id)
                conv_id = create_conversation(user_id)
                return get_conversation(conv_id, user_id)

        return {
            "id": row[0],
            "title": row[1],
            "status": row[2],
            "message_count": row[3],
            "last_message_at": row[4].isoformat() if row[4] else None,
            "metadata": row[5] or {},
            "created_at": row[6].isoformat() if row[6] else None,
        }

    # No active conversation - create new one
    conv_id = create_conversation(user_id)
    return get_conversation(conv_id, user_id)


def list_conversations(
    user_id: int,
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """List user's conversations."""
    with conn().cursor() as cur:
        if status:
            cur.execute(
                """
                SELECT id, title, status, message_count, last_message_at, created_at
                FROM conversations
                WHERE user_id = %s AND status = %s
                ORDER BY last_message_at DESC NULLS LAST
                LIMIT %s OFFSET %s
                """,
                (user_id, status, limit, offset)
            )
        else:
            cur.execute(
                """
                SELECT id, title, status, message_count, last_message_at, created_at
                FROM conversations
                WHERE user_id = %s
                ORDER BY last_message_at DESC NULLS LAST
                LIMIT %s OFFSET %s
                """,
                (user_id, limit, offset)
            )

        rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "title": row[1],
            "status": row[2],
            "message_count": row[3],
            "last_message_at": row[4].isoformat() if row[4] else None,
            "created_at": row[5].isoformat() if row[5] else None,
        }
        for row in rows
    ]


def archive_conversation(conversation_id: int, user_id: int) -> bool:
    """Archive a conversation."""
    with conn().cursor() as cur:
        cur.execute(
            """
            UPDATE conversations
            SET status = 'archived', updated_at = now()
            WHERE id = %s AND user_id = %s
            """,
            (conversation_id, user_id)
        )
        return cur.rowcount > 0


def add_message(
    conversation_id: int,
    user_id: int,
    role: str,
    content: str,
    intent: Optional[str] = None,
    run_id: Optional[int] = None,
    artifact_id: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> int:
    """
    Add a message to a conversation.

    Returns the message ID.
    """
    now = datetime.now(timezone.utc)

    with conn().cursor() as cur:
        # Insert message
        cur.execute(
            """
            INSERT INTO conversation_messages
                (conversation_id, user_id, role, content, intent, run_id, artifact_id, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                conversation_id,
                user_id,
                role,
                content,
                intent,
                run_id,
                artifact_id,
                json.dumps(metadata) if metadata else None,
            )
        )
        msg_id = cur.fetchone()[0]

        # Update conversation metadata
        cur.execute(
            """
            UPDATE conversations
            SET message_count = message_count + 1,
                last_message_at = %s,
                title = COALESCE(title, %s),
                updated_at = now()
            WHERE id = %s
            """,
            (now, _generate_title(content, role), conversation_id)
        )

    return msg_id


def get_messages(
    conversation_id: int,
    user_id: int,
    limit: int = 50,
    before_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Get messages from a conversation."""
    with conn().cursor() as cur:
        if before_id:
            cur.execute(
                """
                SELECT id, role, content, intent, artifact_id, metadata, created_at
                FROM conversation_messages
                WHERE conversation_id = %s AND user_id = %s AND id < %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (conversation_id, user_id, before_id, limit)
            )
        else:
            cur.execute(
                """
                SELECT id, role, content, intent, artifact_id, metadata, created_at
                FROM conversation_messages
                WHERE conversation_id = %s AND user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (conversation_id, user_id, limit)
            )

        rows = cur.fetchall()

    # Reverse to get chronological order
    messages = []
    for row in reversed(rows):
        messages.append({
            "id": row[0],
            "role": row[1],
            "content": row[2],
            "intent": row[3],
            "artifact_id": row[4],
            "metadata": row[5] or {},
            "created_at": row[6].isoformat() if row[6] else None,
        })

    return messages


def get_context_messages(
    conversation_id: int,
    user_id: int,
    max_messages: int = MAX_CONTEXT_MESSAGES,
) -> List[Dict[str, str]]:
    """
    Get recent messages formatted for LLM context.

    Returns list of {role, content} dicts suitable for chat completion.
    """
    messages = get_messages(conversation_id, user_id, limit=max_messages)

    context = []
    total_chars = 0
    max_chars = MAX_CONTEXT_TOKENS * 4  # Rough char-to-token ratio

    for msg in messages:
        content = msg["content"]

        # Truncate long messages
        if len(content) > 1000:
            content = content[:1000] + "..."

        total_chars += len(content)
        if total_chars > max_chars:
            break

        context.append({
            "role": msg["role"],
            "content": content,
            "intent": msg.get("intent"),
        })

    return context


def _generate_title(content: str, role: str) -> Optional[str]:
    """Generate a title from the first user message."""
    if role != "user":
        return None

    # Take first 50 chars, clean up
    title = content[:50].strip()
    if len(content) > 50:
        title += "..."

    return title


def delete_conversation(conversation_id: int, user_id: int) -> bool:
    """Delete a conversation and all its messages."""
    with conn().cursor() as cur:
        cur.execute(
            """
            DELETE FROM conversations
            WHERE id = %s AND user_id = %s
            """,
            (conversation_id, user_id)
        )
        return cur.rowcount > 0
