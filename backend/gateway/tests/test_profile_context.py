"""Legacy mobile inputs must retain their meaning through real planning context."""

from copy import deepcopy
from unittest.mock import MagicMock

import pytest

from gateway.agents.meal_agent import requested_size
from gateway.context import builder
from gateway.services.meal_plans import PlanRecipe, parse_ingredient, recipe_is_allowed
from gateway.services.profile_context import normalize_profile


@pytest.fixture
def profile():
    return {
        "consent_ai": True,
        "household": {"adults": 2, "kids": [{"name": "Child", "age": 0}]},
        "preferences": {"allergies": ["Peanuts"], "diet_style": "vegetarian"},
        "schedule": {"weekday_bedtime": "20:00", "weekend_bedtime": "20:30"},
    }


@pytest.fixture
def context(monkeypatch, profile):
    monkeypatch.setattr(builder, "get_or_create_profile", lambda _: profile)
    monkeypatch.setattr(builder.models, "Household", MagicMock(), raising=False)
    monkeypatch.setattr(builder, "query_memories", lambda *a, **kw: [])
    monkeypatch.setattr(builder, "get_time_context", lambda **kw: {})
    monkeypatch.setattr(builder, "interpret_temporal_reference", lambda *a: {})
    monkeypatch.setattr(builder, "get_graph_context", lambda *a, **kw: "")
    monkeypatch.setattr(builder, "build_cross_domain_context", lambda **kw: {})
    monkeypatch.setattr(builder, "get_user_feedback_stats", lambda *a: {})
    db = MagicMock()
    db.query.return_value.filter.return_value.one_or_none.return_value = None
    return lambda: builder.build_context(db, 1, ["meals"], "Plan 3 dinners")


def recipe(ingredient):
    return PlanRecipe(recipe_id="test", title="Dinner", servings=3,
                      ingredients=[parse_ingredient(ingredient)], instructions=["Prepare and cook."])


def test_legacy_context_preserves_exclusions_age_bedtime_and_servings(profile, context):
    original = deepcopy(profile)
    current = context()["profile"]
    assert requested_size("Plan 3 dinners", current, {}) == (3, 3)
    assert current["household"]["kids"][0]["age_years"] == 0
    assert current["schedule"]["bedtime"]["weekday"] == "20:00"
    assert current["schedule"]["bedtime"]["weekend"] == "20:30"
    assert not recipe_is_allowed(recipe("1 cup peanuts"), current)
    assert not recipe_is_allowed(recipe("1 cup chicken"), current)
    assert recipe_is_allowed(recipe("1 cup rice"), current)
    assert profile == original


def test_canonical_and_legacy_exclusions_are_both_enforced(profile):
    profile["preferences"]["diet"] = {"allergies": ["Milk"], "avoid_ingredients": ["rice"]}
    for ingredient in ("1 cup peanuts", "1 cup cheddar", "1 cup rice"):
        assert not recipe_is_allowed(recipe(ingredient), profile)


def test_canonical_age_and_schedule_take_precedence(profile):
    profile["household"]["kids"][0]["age_years"] = 7
    profile["schedule"]["bedtime"] = {"weekday": "19:00", "weekend": "", "wind_down_minutes": 20}
    normalized = normalize_profile(profile)
    assert normalized["household"]["kids"][0]["age_years"] == 7
    assert normalized["schedule"]["bedtime"] == {
        "weekday": "19:00", "weekend": "", "wind_down_minutes": 20,
    }


@pytest.mark.parametrize("allergies", [42, {}, ["Peanuts", None]])
def test_invalid_exclusions_stop_context_building_instead_of_disappearing(profile, context, allergies):
    profile["preferences"]["allergies"] = allergies
    with pytest.raises(ValueError, match="exclusions"):
        context()


@pytest.mark.parametrize("adults", [True, -1, 25, "2", {}])
def test_invalid_household_counts_require_review(adults):
    with pytest.raises(ValueError, match="adult count"):
        requested_size("Plan 3 dinners", {"household": {"adults": adults}}, {})


def test_canonical_profile_normalization_is_idempotent(profile):
    canonical = normalize_profile(profile)
    canonical["household"]["adults"] = [{"name": "Adult"}, {"name": "Other adult"}]
    assert normalize_profile(canonical) == canonical
    assert requested_size("Plan 3 dinners", canonical, {}) == (3, 3)


def test_legacy_children_alias_keeps_infant_age_without_mutating_profile():
    from gateway.services.profile_context import household_servings, normalize_profile
    original = {"household": {"adults": 2, "children": [{"age": 0.5, "extra": "keep"}]}}
    result = normalize_profile(original)
    assert result["household"]["kids"][0]["age_years"] == 0.5
    assert result["household"]["kids"][0]["extra"] == "keep"
    assert household_servings(result["household"]) == 3
    assert "kids" not in original["household"]


def test_explicit_empty_canonical_children_does_not_revive_a_stale_alias():
    from gateway.services.profile_context import household_servings, normalize_profile
    profile = {"household": {"adults": 2, "kids": [], "children": [{"age": 5}]}}
    assert normalize_profile(profile)["household"]["kids"] == []
    assert household_servings(profile["household"]) == 2


@pytest.mark.parametrize("consent", [False, None, "true", 1])
def test_unverified_consent_does_not_load_memory_or_legacy_context(monkeypatch, consent):
    monkeypatch.setattr(builder, "get_or_create_profile", lambda _: {"consent_ai": consent})
    readers = []
    for name in ["query_memories", "get_graph_context", "build_cross_domain_context", "get_user_feedback_stats"]:
        reader = MagicMock()
        monkeypatch.setattr(builder, name, reader)
        readers.append(reader)
    db = MagicMock()
    result = builder.build_context(db, 7, ["meals"], "Plan dinner")
    assert result["profile"] == {}
    assert result["memories"] == []
    for reader in readers:
        reader.assert_not_called()
    db.query.assert_not_called()


def test_profile_lookup_failure_cannot_reenable_legacy_personalization(monkeypatch):
    monkeypatch.setattr(builder, "get_or_create_profile", MagicMock(side_effect=RuntimeError("unavailable")))
    reader = MagicMock()
    monkeypatch.setattr(builder, "get_graph_context", reader)
    monkeypatch.setattr(builder, "get_time_context", lambda **kw: {})
    db = MagicMock()
    result = builder.build_context(db, 7)
    assert result["memories"] == []
    reader.assert_not_called()
    db.query.assert_not_called()
