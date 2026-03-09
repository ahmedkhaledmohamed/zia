"""Routine run tracking API endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from gateway.auth.dependencies import get_current_user
from gateway.store.routine_runs import (
    start_routine_run,
    update_step_progress,
    complete_routine_run,
    abandon_routine_run,
    get_active_run,
    get_routine_stats,
)
from gateway.services import analytics

router = APIRouter(prefix="/routine-runs", tags=["routine-runs"])


# Request/Response Models

class StartRunRequest(BaseModel):
    artifact_id: Optional[int] = None
    routine_type: str = Field(..., description="Type of routine: bedtime, morning, nap")
    total_steps: int = Field(..., gt=0, description="Total number of steps in the routine")


class StartRunResponse(BaseModel):
    run_id: int
    status: str = "in_progress"


class StepProgressRequest(BaseModel):
    step_order: int = Field(..., ge=0, description="Zero-indexed step number")
    action: str = Field(..., description="Action: start, complete, or skip")


class CompleteRunRequest(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5, description="Optional 1-5 star rating")
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes")


# Endpoints

@router.post("/start", response_model=StartRunResponse)
async def start_run(request: StartRunRequest, user_id: int = Depends(get_current_user)):
    """Start a new routine run."""
    run_id = start_routine_run(
        user_id=user_id,
        artifact_id=request.artifact_id,
        routine_type=request.routine_type,
        total_steps=request.total_steps,
    )

    if run_id is None:
        raise HTTPException(status_code=500, detail="Failed to start routine run")

    return StartRunResponse(run_id=run_id)


@router.post("/{run_id}/step")
async def update_step(
    run_id: int,
    request: StepProgressRequest,
    user_id: int = Depends(get_current_user)
):
    """Update progress on a specific step."""
    if request.action not in ("start", "complete", "skip"):
        raise HTTPException(status_code=400, detail="Action must be start, complete, or skip")

    result = update_step_progress(
        run_id=run_id,
        user_id=user_id,
        step_order=request.step_order,
        action=request.action,
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


@router.post("/{run_id}/complete")
async def complete_run(
    run_id: int,
    request: CompleteRunRequest,
    user_id: int = Depends(get_current_user)
):
    """Complete a routine run with optional rating and notes."""
    result = complete_routine_run(
        run_id=run_id,
        user_id=user_id,
        rating=request.rating,
        notes=request.notes,
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    analytics.capture(user_id, "routine_run_completed", {
        "steps_completed": result.get("steps_completed"),
        "total_steps": result.get("total_steps"),
    })

    return result


@router.post("/{run_id}/abandon")
async def abandon_run(run_id: int, user_id: int = Depends(get_current_user)):
    """Mark a routine run as abandoned."""
    result = abandon_routine_run(run_id=run_id, user_id=user_id)

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


@router.get("/active")
async def get_active(user_id: int = Depends(get_current_user)):
    """Get the user's currently active routine run, if any."""
    run = get_active_run(user_id)

    if run is None:
        return {"active_run": None}

    return {"active_run": run}


@router.get("/stats")
async def get_stats(
    days: int = 30,
    user_id: int = Depends(get_current_user)
):
    """Get routine completion statistics and streak info."""
    stats = get_routine_stats(user_id=user_id, days=days)
    return stats
