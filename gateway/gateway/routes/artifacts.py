"""AI artifacts API routes.

Provides endpoints for saving and listing AI-generated artifacts
such as meal plans and bedtime routines.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

from gateway.auth.dependencies import get_current_user
from gateway.store.artifacts import (
    create_artifact,
    list_artifacts,
    get_artifact,
    delete_artifact,
)
from gateway.services import analytics

router = APIRouter()


# -------- Schemas --------

class ArtifactType(str, Enum):
    """Supported artifact types."""
    meal_plan = "meal_plan"
    bedtime_routine = "bedtime_routine"
    chore_schedule = "chore_schedule"


class ArtifactCreate(BaseModel):
    """Request to create a new artifact."""
    artifact_type: ArtifactType = Field(..., description="Type of artifact")
    title: str = Field(..., min_length=1, max_length=256, description="Human-readable title")
    payload: Dict[str, Any] = Field(..., description="Artifact data as JSON")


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
    artifact_id = create_artifact(
        user_id=user_id,
        artifact_type=artifact.artifact_type.value,
        title=artifact.title,
        payload=artifact.payload
    )

    if not artifact_id:
        raise HTTPException(status_code=500, detail="Failed to create artifact")

    # Fetch the created artifact to return it
    created = get_artifact(artifact_id, user_id)
    if not created:
        raise HTTPException(status_code=500, detail="Failed to retrieve created artifact")

    analytics.capture(user_id, "artifact_saved", {
        "artifact_type": artifact.artifact_type.value,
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
    ok = delete_artifact(artifact_id=artifact_id, user_id=user_id)
    if not ok:
        raise HTTPException(
            status_code=404,
            detail="Artifact not found or access denied"
        )

    analytics.capture(user_id, "artifact_deleted", {
        "artifact_type": existing["artifact_type"] if existing else "unknown",
    })
