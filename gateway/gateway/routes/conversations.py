"""Conversation management API endpoints.

Provides endpoints for managing multi-turn chat conversations.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

from gateway.auth.dependencies import get_current_user
from gateway.store.conversations import (
    create_conversation,
    get_conversation,
    get_or_create_active_conversation,
    list_conversations,
    archive_conversation,
    get_messages,
    delete_conversation,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


# -------- Schemas --------

class ConversationStatus(str, Enum):
    """Conversation status."""
    active = "active"
    archived = "archived"


class ConversationOut(BaseModel):
    """Conversation response."""
    id: int
    title: Optional[str] = None
    status: str
    message_count: int
    last_message_at: Optional[str] = None
    created_at: Optional[str] = None


class MessageOut(BaseModel):
    """Message response."""
    id: int
    role: str
    content: str
    intent: Optional[str] = None
    artifact_id: Optional[int] = None
    created_at: Optional[str] = None


# -------- Endpoints --------

@router.get("/active", response_model=ConversationOut)
def api_get_active_conversation(
    user_id: int = Depends(get_current_user),
):
    """Get or create the user's active conversation.

    Returns the most recent active conversation, or creates a new one
    if none exists or the last one is stale (>2 hours since last message).
    """
    conv = get_or_create_active_conversation(user_id)
    if not conv:
        raise HTTPException(status_code=500, detail="Failed to create conversation")
    return conv


@router.post("/new", response_model=ConversationOut)
def api_create_new_conversation(
    user_id: int = Depends(get_current_user),
):
    """Create a new conversation, archiving any existing active one.

    This is useful when the user explicitly wants to start a fresh conversation.
    """
    # Archive current active conversations
    conversations = list_conversations(user_id, status="active", limit=10)
    for conv in conversations:
        archive_conversation(conv["id"], user_id)

    # Create new
    conv_id = create_conversation(user_id)
    conv = get_conversation(conv_id, user_id)
    if not conv:
        raise HTTPException(status_code=500, detail="Failed to create conversation")
    return conv


@router.get("/", response_model=List[ConversationOut])
def api_list_conversations(
    status: Optional[ConversationStatus] = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: int = Depends(get_current_user),
):
    """List user's conversations.

    Args:
        status: Filter by status (active/archived)
        limit: Maximum number of results
        offset: Pagination offset
    """
    status_str = status.value if status else None
    return list_conversations(user_id, status=status_str, limit=limit, offset=offset)


@router.get("/{conversation_id}", response_model=ConversationOut)
def api_get_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user),
):
    """Get a specific conversation."""
    conv = get_conversation(conversation_id, user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@router.get("/{conversation_id}/messages", response_model=List[MessageOut])
def api_get_conversation_messages(
    conversation_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    before_id: Optional[int] = None,
    user_id: int = Depends(get_current_user),
):
    """Get messages from a conversation.

    Args:
        conversation_id: ID of the conversation
        limit: Maximum number of messages to return
        before_id: Return messages before this ID (for pagination)
    """
    # Verify conversation belongs to user
    conv = get_conversation(conversation_id, user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return get_messages(conversation_id, user_id, limit=limit, before_id=before_id)


@router.post("/{conversation_id}/archive")
def api_archive_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user),
):
    """Archive a conversation."""
    success = archive_conversation(conversation_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "archived"}


@router.delete("/{conversation_id}")
def api_delete_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user),
):
    """Delete a conversation and all its messages."""
    success = delete_conversation(conversation_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "deleted"}
