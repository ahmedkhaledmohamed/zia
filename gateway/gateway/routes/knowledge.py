"""Family Knowledge Graph API routes.

M4.1: Endpoints for viewing and managing what Zia has learned
about a user's family (preferences, schedules, history, patterns).
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from gateway.auth.dependencies import get_current_user
from gateway.services.knowledge_graph import list_facts_for_user
from gateway.store.profile import delete_memory

router = APIRouter(prefix="/profile", tags=["knowledge-graph"])


class KnowledgeFact(BaseModel):
    id: int
    category: str
    summary: str
    subject: str
    predicate: str
    object: str
    confidence: float
    created_at: Optional[str] = None


class KnowledgeResponse(BaseModel):
    facts: List[KnowledgeFact]
    total: int


@router.get("/knowledge", response_model=KnowledgeResponse)
def get_knowledge(
    user_id: int = Depends(get_current_user),
):
    """Get all knowledge graph facts for the authenticated user.

    Returns structured facts grouped by category for display in
    the "What Zia knows about your family" profile section.
    """
    facts = list_facts_for_user(user_id, limit=50)
    return KnowledgeResponse(
        facts=[KnowledgeFact(**f) for f in facts],
        total=len(facts),
    )


@router.delete("/knowledge/{fact_id}", status_code=204)
def delete_knowledge_fact(
    fact_id: int,
    user_id: int = Depends(get_current_user),
):
    """Delete a specific knowledge fact.

    Users can remove facts they don't want Zia to remember.
    """
    ok = delete_memory(user_id=user_id, mem_id=fact_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Fact not found")
