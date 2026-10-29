"""Preview and save dated weeks without altering existing plan/trip snapshots."""

from datetime import date as Date
from datetime import datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from gateway.agents.meal_agent import _catalog, recipe_candidates
from gateway.auth.dependencies import get_current_user
from gateway.routes.artifacts import ArtifactOut
from gateway.services.meal_plans import MealSelection, PlanSelection, build_plan
from gateway.services.meal_weeks import (
    WeekAssignment,
    WeekEdit,
    assign_plan,
    edit_plan,
    plan_payload,
    read_plan,
)
from gateway.store import meal_weeks
from gateway.store.artifacts import get_artifact
from gateway.store.profile import get_or_create_profile

router = APIRouter(prefix="/meal-weeks", tags=["meal-weeks"])


class AssignmentCommit(WeekAssignment):
    request_id: UUID
    preview_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class EditCommit(WeekEdit):
    request_id: UUID
    preview_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class ShoppingChange(BaseModel):
    name: str
    unit: str
    before: float | None
    after: float | None
    was_present: bool
    is_present: bool


class MealDateOut(BaseModel):
    day: int = Field(ge=1, le=7)
    date: Date


class WeekOut(BaseModel):
    artifact: ArtifactOut
    week_id: UUID
    revision: int = Field(ge=1)
    starts_on: Date
    timezone: str
    previous_artifact_id: int | None
    source_artifact_id: int | None
    meal_dates: list[MealDateOut]
    shopping_changes: list[ShoppingChange]
    shopping_policy: Literal["preserve_existing_trips"]


class PreviewOut(BaseModel):
    starts_on: Date
    timezone: str
    expected_artifact_id: int | None
    payload: dict
    shopping_changes: list[ShoppingChange]
    shopping_policy: Literal["preserve_existing_trips"]
    preview_hash: str


class WeekByDateOut(BaseModel):
    starts_on: Date
    week: WeekOut | None


class CurrentWeekOut(WeekByDateOut):
    local_today: Date
    timezone: str


def _recipes(profile, servings):
    records = _catalog()
    return recipe_candidates([{"meta": {**record, "recipe_id": record["id"]}, "distance": 1}
                              for record in records.values()], profile, servings)


def _call(operation):
    try:
        return operation()
    except meal_weeks.WeekConflict as exc:
        raise HTTPException(409, detail={"message": str(exc), "current_artifact_id": exc.current_artifact_id}) from exc
    except LookupError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


def _assign(user_id, request, commit=False):
    assignment = WeekAssignment.model_validate(request.model_dump(exclude={"request_id", "preview_hash"}))

    def content(cur, ids, current):
        source = meal_weeks.read_artifact(cur, assignment.source_artifact_id, ids)
        return assign_plan(source["payload"], assignment, get_or_create_profile(user_id))

    return _call(lambda: meal_weeks.revise_week(
        user_id, assignment.starts_on, assignment.timezone, assignment.expected_artifact_id,
        {"operation": "assign", **request.model_dump(mode="json", exclude={"request_id"})}, content,
        request_id=request.request_id if commit else None,
        preview_hash=request.preview_hash if commit else None))


def _edit(user_id, artifact_id, request, commit=False):
    source = get_artifact(artifact_id, user_id)
    if not source or source["artifact_type"] != "meal_plan" or "_zia_week" not in source["payload"]:
        raise HTTPException(404, detail="Saved meal week not found or access denied.")
    week = source["payload"]["_zia_week"]
    edit = WeekEdit.model_validate(request.model_dump(exclude={"request_id", "preview_hash"}))

    def content(cur, ids, current):
        profile = get_or_create_profile(user_id)
        if edit.operation == "restore":
            target = meal_weeks.read_artifact(cur, edit.restore_artifact_id, ids)
            previous = target["payload"].get("_zia_week", {})
            if previous.get("week_id") != week["week_id"] or previous.get("revision", 0) >= week["revision"]:
                raise ValueError("Choose an earlier revision from this same saved week.")
            return plan_payload(read_plan(target["payload"]).meals, profile)
        replacement = None
        if edit.operation == "replace":
            candidates = _recipes(profile, edit.servings)
            selection = PlanSelection(meals=[MealSelection(recipe_id=edit.recipe_id, servings=edit.servings)])
            replacement = build_plan(selection, candidates, profile, 1, edit.servings).meals[0]
        return edit_plan(current["payload"], Date.fromisoformat(week["starts_on"]), edit, profile, replacement)

    return _call(lambda: meal_weeks.revise_week(
        user_id, Date.fromisoformat(week["starts_on"]), week["timezone"], artifact_id,
        {"artifact_id": artifact_id, **request.model_dump(mode="json", exclude={"request_id"})}, content,
        request_id=request.request_id if commit else None,
        preview_hash=request.preview_hash if commit else None))


@router.get("/recipes")
def recipes(servings: int = Query(4, ge=1, le=24), query: str = Query("", max_length=100),
            user_id: int = Depends(get_current_user)):
    def result():
        candidates = _recipes(get_or_create_profile(user_id), servings)
        matches = [recipe for recipe in candidates.values() if query.casefold() in recipe.title.casefold()]
        return {"recipes": [recipe.model_dump(mode="json") for recipe in matches[:30]],
                "review_status": "Source and kitchen review status unavailable; check household ingredients and product labels."}
    return _call(result)


@router.get("/current", response_model=CurrentWeekOut)
def current_week(timezone: str = Query(..., min_length=1, max_length=100),
                 user_id: int = Depends(get_current_user)):
    try:
        today = datetime.now(ZoneInfo(timezone)).date()
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(422, detail="Choose a valid household timezone.") from exc
    week = meal_weeks.get_active_week(user_id, today)
    start = week["starts_on"] if week else today.isoformat()
    if week and week["timezone"] != timezone:
        raise HTTPException(409, detail={"message": "Use the saved week’s household timezone.",
                                        "timezone": week["timezone"],
                                        "current_artifact_id": week["artifact"]["id"]})
    return {"local_today": today.isoformat(), "starts_on": start, "timezone": timezone, "week": week}


@router.get("/covering", response_model=WeekByDateOut)
def week_covering_date(on: Date, user_id: int = Depends(get_current_user)):
    week = meal_weeks.get_active_week(user_id, on)
    return {"starts_on": week["starts_on"] if week else on.isoformat(), "week": week}


@router.get("/{starts_on}", response_model=WeekByDateOut)
def week_by_date(starts_on: Date, user_id: int = Depends(get_current_user)):
    return {"starts_on": starts_on.isoformat(), "week": meal_weeks.get_week(user_id, starts_on)}


@router.post("/preview", response_model=PreviewOut)
def preview_assignment(request: WeekAssignment, user_id: int = Depends(get_current_user)):
    return _assign(user_id, request)


@router.post("", response_model=WeekOut)
def commit_assignment(request: AssignmentCommit, user_id: int = Depends(get_current_user)):
    return _assign(user_id, request, commit=True)


@router.post("/{artifact_id}/preview", response_model=PreviewOut)
def preview_edit(artifact_id: int, request: WeekEdit, user_id: int = Depends(get_current_user)):
    return _edit(user_id, artifact_id, request)


@router.post("/{artifact_id}/revisions", response_model=WeekOut)
def commit_edit(artifact_id: int, request: EditCommit, user_id: int = Depends(get_current_user)):
    return _edit(user_id, artifact_id, request, commit=True)
