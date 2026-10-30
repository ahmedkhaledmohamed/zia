"""Shopping and inventory must preserve measured amounts and unit identity."""

import json
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def store(monkeypatch):
    from gateway.store import grocery_sessions as module
    connection = MagicMock()
    profile = {"pantry": {"items": [{"name": "rice", "quantity": 2, "unit": "g"}]}}
    update = MagicMock()
    monkeypatch.setattr(module, "get_connection", connection)
    monkeypatch.setattr(module, "get_household_user_ids", lambda uid: [uid])
    return module, connection, profile, update


def test_session_creation_preserves_fractional_and_unknown_amounts(store):
    module, connection, _, _ = store
    cursor = connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [None, (1,)]
    module.create_grocery_session(1, [{"name": "rice", "quantity": 0.75, "unit": "cup"},
                                    {"name": "salt", "quantity": None, "unit": ""}])
    cursor = connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    stored = json.loads(cursor.execute.call_args.args[1][2])
    assert stored[0]["quantity"] == 0.75
    assert stored[1]["quantity"] is None


@pytest.mark.parametrize("action", ["check_item", "skip_item"])
def test_same_ingredient_with_different_units_is_not_checked_together(store, action, monkeypatch):
    module, _, _, _ = store
    session = {"status": "in_progress", "items_total": 2, "items": [
        {"name": "rice", "unit": "cup", "quantity": 1.5, "checked": False, "skipped": False},
        {"name": "rice", "unit": "g", "quantity": 200, "checked": False, "skipped": False},
    ]}
    monkeypatch.setattr(module, "_locked_session", lambda *args: session)
    ambiguous = getattr(module, action)(1, 1, "rice")
    assert "error" in ambiguous
    result = getattr(module, action)(1, 1, "rice", unit="cup")
    assert "error" not in result
    assert session["items"][1]["checked"] is False
    assert session["items"][1]["skipped"] is False
    assert session["items"][0]["checked" if action == "check_item" else "skipped"] is True


def test_pantry_never_adds_different_units_or_unknown_amounts(store):
    module, _, profile, _ = store
    result, added = module._merge_pantry(profile["pantry"], [
        {"name": "rice", "quantity": 1.5, "unit": "cup"},
        {"name": "rice", "quantity": 0.5, "unit": "cup"},
        {"name": "salt", "quantity": None, "unit": ""},
    ])
    assert result["items"] == [
        {"name": "rice", "quantity": 2, "unit": "g"},
        {"name": "rice", "quantity": 2, "unit": "cup"},
    ]
    assert added == ["rice", "rice"]
    assert profile["pantry"]["items"] == [{"name": "rice", "quantity": 2, "unit": "g"}]
