"""AI artifacts API routes.

Provides endpoints for saving and listing AI-generated artifacts
such as meal plans and bedtime routines.
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from gateway.auth.dependencies import get_current_user
from gateway.services import analytics
from gateway.store.artifacts import (
    ArtifactRequestConflict,
    create_artifact,
    delete_artifact,
    get_artifact,
    list_artifacts,
)

router = APIRouter()


# -------- Schemas --------

class ArtifactType(str, Enum):
    """Supported artifact types."""
    meal_plan = "meal_plan"
    bedtime_routine = "bedtime_routine"
    chore_schedule = "chore_schedule"
    activity_plan = "activity_plan"
    lunch_plan = "lunch_plan"
    milestone_check = "milestone_check"
    event_plan = "event_plan"
    travel_plan = "travel_plan"


class ArtifactCreate(BaseModel):
    """Request to create a new artifact."""
    artifact_type: ArtifactType = Field(..., description="Type of artifact")
    title: str = Field(..., min_length=1, max_length=256, description="Human-readable title")
    payload: Dict[str, Any] = Field(..., description="Artifact data as JSON")
    request_id: UUID | None = None


class ArtifactOut(BaseModel):
    """Artifact response."""
    id: int
    user_id: int
    artifact_type: str
    title: str
    payload: Dict[str, Any]
    created_at: str


# -------- Endpoints --------

@router.post("/artifacts", response_model=ArtifactOut)
def api_create_artifact(
    artifact: ArtifactCreate,
    user_id: int = Depends(get_current_user)
):
    """Create a new AI artifact for the authenticated user.

    Args:
        artifact: Artifact creation request
        user_id: Authenticated user ID (injected by dependency)

    Returns:
        Created artifact with ID and timestamp
    """
    try:
        kwargs = {"request_id": str(artifact.request_id)} if artifact.request_id is not None else {}
        artifact_id = create_artifact(
            user_id=user_id,
            artifact_type=artifact.artifact_type.value,
            title=artifact.title,
            payload=artifact.payload,
            **kwargs,
        )
    except ArtifactRequestConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if not artifact_id:
        raise HTTPException(status_code=500, detail="Failed to create artifact")

    # Fetch the created artifact to return it
    created = get_artifact(artifact_id, user_id)
    if not created:
        raise HTTPException(status_code=500, detail="Failed to retrieve created artifact")

    analytics.capture(user_id, "artifact_saved", {
        "artifact_type": artifact.artifact_type.value,
        "artifact_id": artifact_id,
    })

    return ArtifactOut(**created)


@router.get("/artifacts", response_model=list[ArtifactOut])
def api_list_artifacts(
    artifact_type: Optional[ArtifactType] = None,
    limit: int = Query(default=50, le=100, ge=1),
    user_id: int = Depends(get_current_user)
):
    """List AI artifacts for the authenticated user.

    Args:
        artifact_type: Optional filter by artifact type
        limit: Maximum number of artifacts to return (1-100, default 50)
        user_id: Authenticated user ID (injected by dependency)

    Returns:
        List of artifacts ordered by creation date (newest first)
    """
    type_filter = artifact_type.value if artifact_type else None
    artifacts = list_artifacts(
        user_id=user_id,
        artifact_type=type_filter,
        limit=limit
    )

    return [ArtifactOut(**a) for a in artifacts]


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut)
def api_get_artifact(
    artifact_id: int,
    user_id: int = Depends(get_current_user)
):
    """Get a specific artifact by ID.

    Args:
        artifact_id: ID of the artifact
        user_id: Authenticated user ID (injected by dependency)

    Returns:
        Artifact details

    Raises:
        404: If artifact not found or user not authorized
    """
    artifact = get_artifact(artifact_id, user_id)
    if not artifact:
        raise HTTPException(
            status_code=404,
            detail="Artifact not found or access denied"
        )

    return ArtifactOut(**artifact)


@router.delete("/artifacts/{artifact_id}", status_code=204)
def api_delete_artifact(
    artifact_id: int,
    user_id: int = Depends(get_current_user)
):
    """Delete a specific artifact owned by the authenticated user.

    Args:
        artifact_id: ID of the artifact to delete
        user_id: Authenticated user ID (injected by dependency)

    Returns:
        204 No Content on success

    Raises:
        404: If artifact not found or user not authorized
    """
    # Fetch type before deletion for analytics
    existing = get_artifact(artifact_id, user_id)
    if existing and "_zia_week" in existing["payload"]:
        raise HTTPException(409, detail="Dated week revisions preserve saved dinners and shopping snapshots. They cannot be deleted here.")
    ok = delete_artifact(artifact_id=artifact_id, user_id=user_id)
    if not ok:
        raise HTTPException(
            status_code=404,
            detail="Artifact not found or access denied"
        )

    analytics.capture(user_id, "artifact_deleted", {
        "artifact_type": existing["artifact_type"] if existing else "unknown",
    })


# --- M3.3: Share-formatted text for artifacts ---

class ShareTextResponse(BaseModel):
    """Formatted share text for an artifact."""
    artifact_id: int
    artifact_type: str
    share_text: str
    footer: str


@router.get("/artifacts/{artifact_id}/share", response_model=ShareTextResponse)
def api_get_share_text(
    artifact_id: int,
    user_id: int = Depends(get_current_user),
):
    """Get pre-formatted share text for an artifact.

    Returns plain text formatted for sharing via iMessage, WhatsApp, etc.
    Includes a 'Powered by Zia' footer with download link.
    """
    from gateway.services.share_formatter import format_artifact_for_share

    artifact = get_artifact(artifact_id, user_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found or access denied")

    share_text = format_artifact_for_share(
        artifact_type=artifact["artifact_type"],
        title=artifact["title"],
        payload=artifact["payload"],
    )

    analytics.capture(user_id, "share_tapped", {
        "content_type": artifact["artifact_type"],
        "artifact_id": artifact_id,
    })

    return ShareTextResponse(
        artifact_id=artifact_id,
        artifact_type=artifact["artifact_type"],
        share_text=share_text,
        footer="Planned with Zia — zia-app.com",
    )
