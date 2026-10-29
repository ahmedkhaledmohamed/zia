"""Dated meal revisions; recipe content and shopping arithmetic stay deterministic."""

from copy import deepcopy
from datetime import date as Date
from datetime import timedelta
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, model_validator

from gateway.services.meal_plans import (
    PlannedMeal,
    StructuredMealPlan,
    legacy_grocery,
    render_plan,
    saved_plan_shopping_items,
    shopping_list,
    subtract_pantry,
)


class MealDate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_day: int = Field(ge=1, le=14, strict=True)
    date: Date


class WeekAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_artifact_id: int = Field(gt=0, strict=True)
    starts_on: Date
    timezone: str = Field(min_length=1, max_length=100)
    meals: list[MealDate] = Field(min_length=1, max_length=7)
    expected_artifact_id: int | None = Field(default=None, gt=0, strict=True)

    @model_validator(mode="after")
    def validate_calendar(self):
        if self.starts_on.weekday() != 0:
            raise ValueError("Choose the Monday that starts this calendar week.")
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("Choose a valid household timezone.") from exc
        if len({meal.source_day for meal in self.meals}) != len(self.meals):
            raise ValueError("Assign each source dinner at most once.")
        if len({meal.date for meal in self.meals}) != len(self.meals):
            raise ValueError("Assign only one dinner to each date.")
        if any(not self.starts_on <= meal.date < self.starts_on + timedelta(days=7) for meal in self.meals):
            raise ValueError("Every dinner must belong to the selected calendar week.")
        return self


class WeekEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Literal["move", "replace", "restore"]
    date: Date | None = None
    target_date: Date | None = None
    recipe_id: str | None = Field(default=None, min_length=1, max_length=256)
    servings: int | None = Field(default=None, ge=1, le=24, strict=True)
    restore_artifact_id: int | None = Field(default=None, gt=0, strict=True)

    @model_validator(mode="after")
    def validate_operation(self):
        fields = {name for name in ("date", "target_date", "recipe_id", "servings", "restore_artifact_id")
                  if getattr(self, name) is not None}
        required = {"move": {"date", "target_date"}, "replace": {"date", "recipe_id", "servings"},
                    "restore": {"restore_artifact_id"}}[self.operation]
        if fields != required:
            raise ValueError("Supply only the fields needed by this dinner change.")
        return self


def read_plan(payload: dict) -> StructuredMealPlan:
    meta = payload.get("meta")
    value = payload.get("meal_plan") if "meal_plan" in payload else (
        meta.get("meal_plan") if isinstance(meta, dict) else None)
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise ValueError("This saved plan needs structured recipe review.")
    plan = StructuredMealPlan.model_validate(value)
    for meal in value["meals"]:
        if type(meal.get("day")) is not int or type(meal.get("servings")) is not int:
            raise ValueError("Review this saved plan’s day numbers and servings.")
        for ingredient in meal.get("ingredients", []):
            quantity = ingredient.get("quantity")
            if quantity is not None and type(quantity) not in (int, float):
                raise ValueError("Saved recipe quantities must be numbers or unknown.")
    if any(not meal.title.strip() or not meal.recipe_id.strip()
           or any(not step.strip() for step in meal.instructions)
           or any(not item.name.strip() for item in meal.ingredients) for meal in plan.meals):
        raise ValueError("This saved plan needs complete recipes before assigning dates.")
    if len({meal.day for meal in plan.meals}) != len(plan.meals):
        raise ValueError("This saved plan has duplicate day numbers and needs review.")
    return plan


def plan_payload(meals: list[PlannedMeal], profile: dict) -> dict:
    """Rebuild all producer/legacy projections from the same selected recipes."""
    meals = sorted(meals, key=lambda meal: meal.day)
    groceries = shopping_list(meals)
    plan = StructuredMealPlan(meals=meals, groceries=groceries, missing_groceries=[])
    # Revalidate exclusions even for unchanged dinners, using current context.
    saved_plan_shopping_items(plan, profile, use_pantry=False)
    pantry = (profile.get("pantry") or {}).get("items") or []
    plan.missing_groceries = subtract_pantry(groceries, pantry)
    return {"plan_text": render_plan(plan), "meal_plan": plan.model_dump(mode="json"),
            "grocery": legacy_grocery(groceries)}


def assign_plan(payload: dict, assignment: WeekAssignment, profile: dict) -> dict:
    source = {meal.day: meal for meal in read_plan(payload).meals}
    meals = []
    for item in assignment.meals:
        if item.source_day not in source:
            raise ValueError("A selected dinner is missing from this saved plan.")
        meals.append(source[item.source_day].model_copy(deep=True, update={
            "day": (item.date - assignment.starts_on).days + 1}))
    return plan_payload(meals, profile)


def date_slot(value: Date, starts_on: Date) -> int:
    offset = (value - starts_on).days
    if not 0 <= offset < 7:
        raise ValueError("Choose a date in this saved week.")
    return offset + 1


def edit_plan(payload: dict, starts_on: Date, edit: WeekEdit, profile: dict,
              replacement: PlannedMeal | None = None) -> dict:
    meals = {meal.day: meal.model_copy(deep=True) for meal in read_plan(payload).meals}
    source = date_slot(edit.date, starts_on)
    if source not in meals:
        raise ValueError("There is no dinner on this date. Choose a planned dinner.")
    if edit.operation == "move":
        target = date_slot(edit.target_date, starts_on)
        if target == source:
            raise ValueError("Choose a different dinner date.")
        moved = meals.pop(source)
        if target in meals:
            meals[source] = meals.pop(target).model_copy(update={"day": source})
        meals[target] = moved.model_copy(update={"day": target})
    elif edit.operation == "replace":
        if replacement is None or replacement.recipe_id != edit.recipe_id or replacement.servings != edit.servings:
            raise ValueError("Select an available recipe and its servings before replacing dinner.")
        meals[source] = replacement.model_copy(deep=True, update={"day": source})
    else:
        raise ValueError("Restore requires an earlier revision from the same week.")
    return plan_payload(list(meals.values()), profile)


def shopping_changes(before: dict | None, after: dict) -> list[dict]:
    """Keep exact unit identity and unknown totals; never subtract guessed amounts."""
    def indexed(payload):
        return {(item.name, item.unit): item for item in shopping_list(read_plan(payload).meals)} if payload else {}
    old, new = indexed(before), indexed(after)
    changes = []
    for key in sorted(old.keys() | new.keys()):
        previous, current = old.get(key), new.get(key)
        if previous and current and previous.quantity == current.quantity:
            continue
        changes.append({"name": key[0], "unit": key[1],
                        "before": previous.quantity if previous else None,
                        "after": current.quantity if current else None,
                        "was_present": previous is not None, "is_present": current is not None})
    return changes


def public_week(artifact: dict) -> dict:
    week = artifact["payload"]["_zia_week"]
    start = Date.fromisoformat(week["starts_on"])
    plan = read_plan(artifact["payload"])
    visible = deepcopy(artifact)
    visible["payload"] = {key: value for key, value in visible["payload"].items() if not key.startswith("_zia_")}
    return {"artifact": visible, "week_id": week["week_id"], "revision": week["revision"],
            "starts_on": start.isoformat(), "timezone": week["timezone"],
            "previous_artifact_id": week.get("previous_artifact_id"),
            "source_artifact_id": week.get("source_artifact_id"),
            "shopping_changes": week.get("shopping_changes", []),
            "shopping_policy": "preserve_existing_trips",
            "meal_dates": [{"day": meal.day, "date": (start + timedelta(days=meal.day - 1)).isoformat()}
                           for meal in sorted(plan.meals, key=lambda meal: meal.day)]}
