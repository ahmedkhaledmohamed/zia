from copy import deepcopy
from datetime import date
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from gateway.auth.dependencies import get_current_user
from gateway.routes import meal_weeks as routes
from gateway.services.meal_plans import Ingredient, PlannedMeal
from gateway.services.meal_weeks import (
    WeekAssignment,
    WeekEdit,
    assign_plan,
    edit_plan,
    plan_payload,
    read_plan,
    shopping_changes,
)
from gateway.store.meal_weeks import WeekConflict

MONDAY = date(2026, 10, 26)
PROFILE = {"household": {"adults": [{}, {}]}, "preferences": {}, "pantry": {"items": []}}


def dinner(day, name="rice", quantity=0.75, unit="cup"):
    return PlannedMeal(day=day, recipe_id=name, title=f"{name} dinner", servings=2,
                       ingredients=[Ingredient(name=name, quantity=quantity, unit=unit, source_text=name)],
                       instructions=[f"Cook {name} according to its packet instructions."])


def payload():
    return plan_payload([dinner(1), dinner(2, "beans", 1.5, "can"), dinner(3, "salt", None, "")], PROFILE)


def assignment(**changes):
    values = {"source_artifact_id": 12, "starts_on": "2026-10-26", "timezone": "America/Toronto",
              "meals": [{"source_day": 1, "date": "2026-10-29"}, {"source_day": 3, "date": "2026-10-31"}]}
    return WeekAssignment.model_validate({**values, **changes})


def test_assigning_selected_dinners_preserves_source_and_unknown_quantities():
    original = payload()
    before = deepcopy(original)
    result = assign_plan(original, assignment(), PROFILE)
    plan = read_plan(result)
    assert [meal.day for meal in plan.meals] == [4, 6]
    assert [meal.recipe_id for meal in plan.meals] == ["rice", "salt"]
    assert plan.groceries[0].quantity == 0.75
    assert plan.groceries[1].quantity is None
    assert "beans" not in str(result)
    assert original == before


@pytest.mark.parametrize("changes", [
    {"starts_on": "2026-11-02"}, {"timezone": "Missing/Timezone"},
    {"meals": [{"source_day": 1, "date": "2026-11-02"}]},
    {"meals": [{"source_day": 1, "date": "2026-10-26"}, {"source_day": 1, "date": "2026-10-27"}]},
    {"meals": [{"source_day": 1, "date": "2026-10-26"}, {"source_day": 2, "date": "2026-10-26"}]},
])
def test_assignment_rejects_ambiguous_or_out_of_week_dates(changes):
    with pytest.raises(ValidationError):
        assignment(**changes)


def test_move_swaps_occupied_dates_and_keeps_all_quantities():
    original = payload()
    result = edit_plan(original, MONDAY, WeekEdit(operation="move", date="2026-10-26", target_date="2026-10-27"), PROFILE)
    assert [meal.recipe_id for meal in read_plan(result).meals] == ["beans", "rice", "salt"]
    assert shopping_changes(original, result) == []
    assert read_plan(original).meals[0].recipe_id == "rice"


def test_move_to_empty_day_does_not_copy_or_drop_the_dinner():
    result = edit_plan(payload(), MONDAY, WeekEdit(operation="move", date="2026-10-26", target_date="2026-11-01"), PROFILE)
    assert [(meal.day, meal.recipe_id) for meal in read_plan(result).meals] == [(2, "beans"), (3, "salt"), (7, "rice")]


def test_single_replacement_keeps_other_recipes_exactly_and_rebuilds_groceries():
    original = payload()
    result = edit_plan(original, MONDAY,
                       WeekEdit(operation="replace", date="2026-10-26", recipe_id="potato", servings=2),
                       PROFILE, dinner(1, "potato", 2, ""))
    assert read_plan(result).meals[1:] == read_plan(original).meals[1:]
    changes = shopping_changes(original, result)
    assert {item["name"] for item in changes} == {"rice", "potato"}
    removed = next(item for item in changes if item["name"] == "rice")
    assert removed == {"name": "rice", "unit": "cup", "before": 0.75, "after": None,
                       "was_present": True, "is_present": False}


def test_an_unknown_amount_is_distinct_from_an_absent_ingredient():
    before = plan_payload([dinner(1, "salt", None, "")], PROFILE)
    after = plan_payload([dinner(1, "rice", 200, "g")], PROFILE)
    removed = next(item for item in shopping_changes(before, after) if item["name"] == "salt")
    assert removed["was_present"] and not removed["is_present"] and removed["before"] is None


def test_edits_recheck_current_exclusions_including_unchanged_meals():
    profile = deepcopy(PROFILE)
    profile["preferences"] = {"allergies": ["beans"]}
    with pytest.raises(ValueError, match="exclusions"):
        edit_plan(payload(), MONDAY, WeekEdit(operation="move", date="2026-10-26", target_date="2026-10-27"), profile)


@pytest.mark.parametrize("body", [
    {"operation": "move", "date": "2026-10-26"},
    {"operation": "replace", "date": "2026-10-26", "recipe_id": "rice", "servings": True},
    {"operation": "restore", "restore_artifact_id": 1, "date": "2026-10-26"},
])
def test_edit_operation_fields_are_explicit(body):
    with pytest.raises(ValidationError):
        WeekEdit.model_validate(body)


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(routes.router, prefix="/v1")
    app.dependency_overrides[get_current_user] = lambda: 1
    return TestClient(app)


def test_conflict_response_exposes_current_version_for_reload(client):
    with patch.object(routes.meal_weeks, "revise_week", side_effect=WeekConflict("Reload the saved week.", 27)):
        response = client.post("/v1/meal-weeks/preview", json=assignment().model_dump(mode="json"))
    assert response.status_code == 409
    assert response.json()["detail"]["current_artifact_id"] == 27


def test_missing_household_artifact_does_not_reveal_week_content(client):
    with patch.object(routes, "get_artifact", return_value=None):
        response = client.post("/v1/meal-weeks/99/preview", json={"operation": "move", "date": "2026-10-26", "target_date": "2026-10-27"})
    assert response.status_code == 404


def test_invalid_timezone_is_a_reviewable_error(client):
    response = client.get("/v1/meal-weeks/current?timezone=Missing/Timezone")
    assert response.status_code == 422


def test_boolean_recipe_quantity_is_not_promoted_to_one():
    raw = payload()
    raw["meal_plan"]["meals"][0]["ingredients"][0]["quantity"] = True
    with pytest.raises(ValueError, match="numbers or unknown"):
        read_plan(raw)


def test_shared_week_fixture_matches_producer_models_and_preview_receipt():
    import json
    from pathlib import Path

    from gateway.services.meal_weeks import public_week
    from gateway.store.meal_weeks import digest

    fixture = json.loads((Path(__file__).parents[3] / "contracts/fixtures/meal_week_contract.json").read_text())
    preview = dict(fixture["preview"])
    supplied_hash = preview.pop("preview_hash")
    rebuilt = plan_payload(read_plan(preview["payload"]).meals, PROFILE)
    assert rebuilt == preview["payload"]
    assert digest(preview) == supplied_hash
    saved = fixture["saved_week"]
    raw = deepcopy(saved["artifact"])
    raw["payload"]["_zia_week"] = {key: saved[key] for key in (
        "week_id", "revision", "starts_on", "timezone", "previous_artifact_id", "source_artifact_id", "shopping_changes")}
    raw["payload"]["_zia_week"]["request_hash"] = "private-operation-metadata"
    produced = public_week(raw)
    assert produced == saved
    assert routes.WeekOut.model_validate(produced).model_dump(mode="json") == saved
    assert routes.PreviewOut.model_validate(fixture["preview"]).model_dump(mode="json") == fixture["preview"]


def test_current_week_uses_household_local_date_not_the_server_utc_date(client):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    class Clock:
        @staticmethod
        def now(zone):
            return datetime(2026, 10, 25, 23, 30, tzinfo=ZoneInfo("UTC")).astimezone(zone)

    with patch.object(routes, "datetime", Clock), patch.object(routes.meal_weeks, "get_active_week", return_value=None):
        tokyo = client.get("/v1/meal-weeks/current?timezone=Asia/Tokyo").json()
        toronto = client.get("/v1/meal-weeks/current?timezone=America/Toronto").json()
    assert tokyo["local_today"] == "2026-10-26"
    assert tokyo["starts_on"] == "2026-10-26"
    assert toronto["local_today"] == "2026-10-25"
    assert toronto["starts_on"] == "2026-10-25"


def test_a_rolling_week_can_start_today_and_keep_dinners_in_their_actual_dates():
    request = assignment(starts_on="2026-10-29")
    result = assign_plan(payload(), request, PROFILE)
    assert [meal.day for meal in read_plan(result).meals] == [1, 3]


def test_covering_lookup_uses_the_explicit_date_for_future_assignment_review(client):
    with patch.object(routes.meal_weeks, "get_active_week", return_value=None) as lookup:
        response = client.get("/v1/meal-weeks/covering?on=2026-11-04")
    assert response.status_code == 200
    assert response.json() == {"starts_on": "2026-11-04", "week": None}
    lookup.assert_called_once_with(1, date(2026, 11, 4))
