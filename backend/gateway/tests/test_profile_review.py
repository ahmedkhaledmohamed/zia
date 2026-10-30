"""Task-context reviews, stale editors and safe receipt recovery."""
from copy import deepcopy
from uuid import uuid4

import pytest

from gateway.services.profile_review import META, ContextConflict, merge_context, revision, snapshot


def profile():
    return {"user_id": 1, "consent_ai": True, "consent_analytics": False,
        "household": {"adults": 2, "kids": [{"name": "Synthetic infant", "age": 0.5, "extra": "keep"}]},
        "pantry": {"items": []}, "schedule": {"weekday_bedtime": "8:00 PM", "weekend_bedtime": "8:30 PM"},
        "preferences": {"allergies": ["Peanuts"], "diet": {"avoid_ingredients": ["sesame"]}, "theme": "dark"}}


def save(base, patch=None, reviewed=("meals",), key=None):
    return merge_context(base, patch or {}, reviewed, key or uuid4(), revision(base))


def test_meal_review_preserves_every_existing_field_and_does_not_need_bedtime():
    before = profile(); before["schedule"] = {"bedtime": "unrelated malformed legacy value"}
    original = deepcopy(before)
    updated, receipt, write = save(before)
    public = snapshot(updated, receipt)
    assert write and public["context_reviews"] == {"meals": True, "routines": False}
    assert before == original
    assert public["household"] == before["household"]
    assert public["preferences"] == before["preferences"]
    assert META not in public["preferences"]
    assert public["context_write_receipt"]["is_current"]


def test_routine_review_does_not_require_or_clear_food_context():
    before = profile(); before["preferences"]["diet"] = {"allergies": 123}
    updated, _, _ = save(before, reviewed=("routines",))
    assert snapshot(updated)["context_reviews"] == {"meals": False, "routines": True}
    assert updated["preferences"]["diet"] == {"allergies": 123}


def test_legacy_edit_invalidates_only_relevant_review_and_cannot_overwrite_metadata():
    base, _, _ = save(profile(), reviewed=("meals", "routines"))
    current = snapshot(base)
    assert all(current["context_reviews"].values())
    old_marker = {"version": 0, "reviews": {"meals": "untrusted"}}
    changed, _, _ = merge_context(base, {"preferences": {"allergies": ["Peanuts", "Milk"], META: old_marker}})
    assert snapshot(changed)["context_reviews"] == {"meals": False, "routines": True}
    assert revision(changed) != current["context_revision"]


def test_pantry_and_consent_updates_do_not_conflict_with_a_context_editor():
    before = profile(); tag = revision(before)
    updated, _, _ = merge_context(before, {"pantry": {"items": [{"name": "rice", "quantity": 0.75}]}, "consent_ai": False})
    assert revision(updated) == tag
    saved, _, _ = merge_context(updated, {"household": {"notes": "Synthetic note"}}, [], uuid4(), tag)
    assert saved["pantry"] == updated["pantry"] and not saved["consent_ai"]


def test_recent_replay_returns_receipt_without_overwriting_a_later_change():
    before = profile(); key = uuid4(); patch = {"household": {"notes": "First"}}
    first, receipt, _ = merge_context(before, patch, ["meals"], key, revision(before))
    latest, _, _ = merge_context(first, {"household": {"notes": "Later"}})
    replay, same_receipt, write = merge_context(latest, patch, ["meals"], key, revision(before))
    assert not write and replay == latest and same_receipt == receipt
    assert not snapshot(replay, same_receipt)["context_write_receipt"]["is_current"]
    with pytest.raises(ContextConflict, match="different details"):
        merge_context(latest, {"household": {"notes": "Different"}}, ["meals"], key, revision(before))


def test_stale_edit_never_replaces_newer_exclusions():
    before = profile(); tag = revision(before)
    later, _, _ = save(before, {"preferences": {"allergies": ["Milk", "Peanuts"]}})
    original = deepcopy(later)
    with pytest.raises(ContextConflict, match="changed elsewhere"):
        merge_context(later, {"preferences": {"allergies": []}}, ["meals"], uuid4(), tag)
    assert later == original


def test_expired_receipt_fails_safely_even_after_context_returns_to_old_values():
    original = profile(); tag = revision(original); key = uuid4()
    current, _, _ = merge_context(original, {}, ["meals"], key, tag)
    for _ in range(17):
        current, _, _ = save(current)
    assert revision(current) != tag
    with pytest.raises(ContextConflict):
        merge_context(current, {}, ["meals"], key, tag)


@pytest.mark.parametrize("field,value", [("adults", True), ("adults", -1), ("kids", [{"age_years": True}]), ("kids", [{"age_years": -1}])])
def test_invalid_household_cannot_be_marked_reviewed(field, value):
    before = profile(); before["household"][field] = value
    with pytest.raises((TypeError, ValueError)):
        save(before)


def test_canonical_fixture_matches_real_profile_producer():
    import json
    from pathlib import Path

    fixture = json.loads((Path(__file__).parents[3] / "contracts/fixtures/profile_context_contract.json").read_text())
    before = fixture["before"]
    assert snapshot(before) == before
    request = fixture["request"]
    updated, receipt, _ = merge_context(before, {"preferences": request["preferences"]},
        request["review_context"], request["request_id"], request["expected_context_revision"])
    assert snapshot(updated, receipt) == fixture["after"]


def test_route_validates_guard_pairs_and_returns_explicit_conflict(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from gateway.auth.dependencies import get_current_user
    from gateway.routes import memory

    app = FastAPI(); app.include_router(memory.router)
    app.dependency_overrides[get_current_user] = lambda: 1
    monkeypatch.setattr(memory, "get_or_create_profile", lambda _: snapshot(profile()))
    calls = []
    def update(user_id, patch, **kwargs):
        calls.append((user_id, patch, kwargs))
        raise ContextConflict("Household details changed elsewhere.")
    monkeypatch.setattr(memory, "update_profile", update)
    client = TestClient(app)
    assert client.patch("/profile", json={"review_context": ["meals"]}).status_code == 422
    assert client.patch("/profile", json={"expected_context_revision": revision(profile())}).status_code == 422
    assert not calls
    response = client.patch("/profile", json={"expected_context_revision": revision(profile()),
        "request_id": str(uuid4()), "review_context": ["meals"], "preferences": {"diet": {"allergies": []}}})
    assert response.status_code == 409
    assert "changed elsewhere" in response.json()["detail"]
    assert calls[0][0] == 1
    assert calls[0][1] == {"preferences": {"diet": {"allergies": []}}}
    assert calls[0][2]["expected_revision"] == revision(profile())


def test_chore_context_save_checks_members_without_requiring_food_or_bedtime():
    before = profile(); before["preferences"]["diet"] = {"allergies": 123}; before["schedule"] = {"bedtime": "legacy"}
    saved, _, _ = save(before, {"household": {"notes": "Synthetic note"}}, reviewed=())
    assert saved["preferences"]["diet"] == before["preferences"]["diet"]
    assert saved["schedule"] == before["schedule"]
    with pytest.raises(ValueError, match="members"):
        save(before, {"household": {"adults": 0, "kids": []}}, reviewed=())
