"""HTTP/domain contract: assist -> saved plan -> shopping -> pantry.

Only provider and persistence boundaries are replaced. The real orchestrator,
meal validation, HTTP request/response schemas and shopping arithmetic execute.
"""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.agents import meal_agent
from gateway.auth.dependencies import get_current_user
from gateway.routes import artifacts, assist, grocery_sessions
from gateway.store import grocery_sessions as shopping_store


def events(text):
    decoder = json.JSONDecoder()
    while text.strip():
        obj, end = decoder.raw_decode(text.lstrip())
        yield obj
        text = text.lstrip()[end:]


@pytest.fixture
def workflow(monkeypatch):
    profile = {"preferences": {}, "pantry": {"items": [
        {"name": "rice", "quantity": 0.25, "unit": "cup"},
    ]}}
    monkeypatch.setattr(assist, "build_context", lambda **kw: {"profile": profile})
    monkeypatch.setattr(assist, "precheck", lambda domain, profile, goal:
                        {"ok": True, "goal_sanitized": goal})
    monkeypatch.setattr(assist, "postcheck", lambda domain, text: {"text": text})
    monkeypatch.setattr(assist, "ensure_safe_prompt", lambda *a, **kw: None)
    monkeypatch.setattr(assist, "enforce_budget", lambda *a: None)
    monkeypatch.setattr(assist, "get_or_create_active_conversation", lambda uid: {"id": 3})
    monkeypatch.setattr(assist, "get_context_messages", lambda *a: [])
    monkeypatch.setattr(assist, "add_message", MagicMock())
    monkeypatch.setattr(assist, "kg_extract_and_store", MagicMock())
    monkeypatch.setattr(assist, "_incr_cost", MagicMock())
    monkeypatch.setattr(assist, "ONLINE_EVAL_SAMPLE_PCT", 0)
    monkeypatch.setattr(assist, "EXPERIMENTS", {})
    monkeypatch.setattr(assist, "get_or_create_profile", lambda uid: profile)
    monkeypatch.setattr(meal_agent, "embed_and_retrieve", AsyncMock(return_value=[{
        "distance": 0.1, "meta": {
            "recipe_id": "rice-beans", "title": "Rice and beans", "servings": 4,
            "ingredients": ["1/2 cup rice", "1 can beans", "Salt to taste"],
            "instructions": ["Cook 1/2 cup rice until tender.",
                             "Stir in 1 can beans and season to taste."],
        },
    }]))
    model = MagicMock(return_value={
        "text": '{"meals":[{"recipe_id":"rice-beans","servings":6}]}',
        "usage": {"total_tokens": 100}, "cost_usd": 0.001,
    })
    monkeypatch.setattr(meal_agent, "call_llm_chat", model)
    monkeypatch.setattr(meal_agent, "choose_model", lambda *a: "test/model")

    records = {}

    def save_artifact(**kw):
        record = {"id": 12, "created_at": "2026-10-27T12:00:00Z", **kw}
        records[12] = json.loads(json.dumps(record))
        return 12

    monkeypatch.setattr(artifacts, "create_artifact", save_artifact)
    monkeypatch.setattr(artifacts, "get_artifact", lambda artifact_id, user_id: records[artifact_id])
    monkeypatch.setattr(grocery_sessions, "get_artifact", lambda artifact_id, user_id: records.get(artifact_id))
    monkeypatch.setattr(grocery_sessions, "get_or_create_profile", lambda uid: profile)
    sessions = {}

    def create_session(**kw):
        sessions[20] = {
            "id": 20, "status": "in_progress", "items_checked": 0,
            "items_total": len(kw["items"]), "started_at": None,
            **kw, "items": [{**item, "checked": False, "checked_at": None, "skipped": False}
                            for item in json.loads(json.dumps(kw["items"]))],
        }
        return 20

    monkeypatch.setattr(grocery_sessions, "get_active_session", lambda uid: sessions.get(20))
    monkeypatch.setattr(grocery_sessions, "create_grocery_session", create_session)
    monkeypatch.setattr(grocery_sessions, "get_session", lambda sid, uid: sessions[sid])
    monkeypatch.setattr(shopping_store, "_locked_session", lambda cur, sid, ids: sessions[sid])
    monkeypatch.setattr(shopping_store, "get_connection", MagicMock())
    monkeypatch.setattr(shopping_store, "get_household_user_ids", lambda uid: [uid])
    def update_pantry(cur, uid, items):
        profile["pantry"], added = shopping_store._merge_pantry(profile["pantry"], items)
        return added

    monkeypatch.setattr(shopping_store, "_update_pantry", update_pantry)
    app = FastAPI()
    for router in [assist.router, artifacts.router, grocery_sessions.router]:
        app.include_router(router, prefix="/v1")
    app.dependency_overrides[get_current_user] = lambda: 1
    app.dependency_overrides[assist.get_db] = lambda: MagicMock()

    async def no_limit():
        return None

    app.dependency_overrides[assist.rate_limiter] = no_limit
    return TestClient(app), profile, model


def test_generation_save_reload_shop_and_inventory_preserve_the_plan(workflow):
    client, profile, _ = workflow
    response = client.post("/v1/assist/stream", json={
        "goal": "Plan 1 dinner", "mode": "meals", "plan_duration": 1, "servings": 6,
    })
    stream = list(events(response.text))
    assert not any(e["event"] == "error" for e in stream)
    final = next(e["data"] for e in stream if e["event"] == "final")
    golden = json.loads((Path(__file__).resolve().parents[3] / "contracts/fixtures/meal_plan_contract.json").read_text())
    assert final["meta"]["meal_plan"] == golden["meta"]["meal_plan"]
    plan = final["meta"]["meal_plan"]
    saved = client.post("/v1/artifacts", json={
        "artifact_type": "meal_plan", "title": "Dinner",
        "payload": {"plan_text": final["plan_text"], "meal_plan": plan},
    })
    assert saved.status_code == 200
    restored = client.get("/v1/artifacts/12").json()["payload"]["meal_plan"]
    assert restored == plan
    # Same fields the iOS canonical model sends to shopping sessions.
    items = [{k: i[k] for k in ["name", "quantity", "unit", "aisle"]} for i in restored["groceries"]]
    session = client.post("/v1/grocery-sessions/start", json={"artifact_id": 12, "items": items})
    assert session.status_code == 200
    shared_session = json.loads((Path(__file__).resolve().parents[3] / "contracts/fixtures/grocery_session_contract.json").read_text())
    assert {key: session.json().get(key) for key in shared_session} == shared_session
    assert session.json()["items"][0]["quantity"] == 0.75
    assert session.json()["items"][-1]["quantity"] is None
    assert client.post("/v1/grocery-sessions/start", json={"artifact_id": 12, "items": items}).json()["id"] == 20
    for index, item in enumerate(items):
        result = client.post("/v1/grocery-sessions/20/check", json={
            "item_name": item["name"], "unit": item["unit"], "checked": True,
        })
        assert result.status_code == 200
        if index == 0:
            progress = json.loads((Path(__file__).resolve().parents[3] / "contracts/fixtures/grocery_progress_contract.json").read_text())
            assert result.json() == progress
    completed = client.post("/v1/grocery-sessions/20/complete", json={})
    assert completed.status_code == 200
    completion = json.loads((Path(__file__).resolve().parents[3] / "contracts/fixtures/grocery_completion_contract.json").read_text())
    assert completed.json() == completion
    assert profile["pantry"]["items"] == [
        {"name": "rice", "quantity": 1.0, "unit": "cup"},
        {"name": "beans", "quantity": 1.5, "unit": "can"},
    ]


@pytest.mark.parametrize("field,value", [("servings", 0), ("servings", 25),
                                         ("plan_duration", 0), ("plan_duration", 15)])
def test_invalid_request_sizes_do_not_reach_model(workflow, field, value):
    client, _, model = workflow
    response = client.post("/v1/assist/stream", json={"goal": "Dinner", "mode": "meals", field: value})
    assert response.status_code == 422
    model.assert_not_called()


def save_plan(client):
    response = client.post("/v1/assist/stream", json={
        "goal": "Plan 1 dinner", "mode": "meals", "plan_duration": 1, "servings": 6,
    })
    final = next(e["data"] for e in events(response.text) if e["event"] == "final")
    saved = client.post("/v1/artifacts", json={
        "artifact_type": "meal_plan", "title": "Dinner",
        "payload": {"plan_text": final["plan_text"], "meal_plan": final["meta"]["meal_plan"]},
    })
    assert saved.status_code == 200
    return saved.json()["id"]


def test_saved_plan_rechecks_changed_allergies_before_start_or_resume(workflow):
    client, profile, _ = workflow
    artifact_id = save_plan(client)
    body = {"artifact_id": artifact_id, "items": []}
    profile["preferences"] = {"diet": {"allergies": ["beans"]}}
    assert client.post("/v1/grocery-sessions/start", json=body).status_code == 400

    profile["preferences"] = {}
    assert client.post("/v1/grocery-sessions/start", json=body).status_code == 200
    profile["preferences"] = {"diet": {"allergies": ["beans"]}}
    assert client.post("/v1/grocery-sessions/start", json=body).status_code == 400


def test_saved_plan_rechecks_legacy_android_exclusions(workflow):
    client, profile, _ = workflow
    artifact_id = save_plan(client)
    profile["preferences"] = {"allergies": ["beans"]}
    assert client.post("/v1/grocery-sessions/start", json={
        "artifact_id": artifact_id, "items": [],
    }).status_code == 400


def test_invalid_context_returns_review_error_before_model_use(workflow, monkeypatch):
    client, _, model = workflow

    def invalid_context(**kwargs):
        raise ValueError("Review your household exclusions before planning.")

    monkeypatch.setattr(assist, "build_context", invalid_context)
    response = client.post("/v1/assist/stream", json={"goal": "Dinner", "mode": "meals"})
    assert response.status_code == 400
    assert "exclusions" in response.json()["detail"]
    model.assert_not_called()


@pytest.mark.parametrize("empty_stream", [False, True])
def test_failed_generation_does_not_record_success_or_charge(workflow, monkeypatch, empty_stream):
    from gateway.agents.llm_runtime import ProviderRequestError

    client, _, model = workflow
    model.side_effect = ProviderRequestError("Generation is temporarily unavailable. Please try again later.")
    if empty_stream:
        async def no_result(**kwargs):
            if False:
                yield ("", None)
        orchestrator = MagicMock()
        orchestrator.run_streaming = no_result
        monkeypatch.setattr(assist, "ParentingOrchestrator", lambda db: orchestrator)
    database = MagicMock()
    analytics = MagicMock()
    monkeypatch.setattr(assist, "SessionLocal", database)
    monkeypatch.setattr(assist.analytics, "capture", analytics)
    response = client.post("/v1/assist/stream", json={
        "goal": "Plan 1 dinner", "mode": "meals", "plan_duration": 1, "servings": 6,
    })
    stream = list(events(response.text))
    assert [e["event"] for e in stream] == ["context", "error"]
    database.assert_not_called()
    assist._incr_cost.assert_not_called()
    assist.kg_extract_and_store.assert_not_called()
    assert not any(call.args[1] == "ai_request_completed" for call in analytics.call_args_list)
    assert not any(call.kwargs.get("role") == "assistant" for call in assist.add_message.call_args_list)


def test_saved_plan_items_come_from_meals_and_current_pantry(workflow):
    client, profile, _ = workflow
    artifact_id = save_plan(client)
    profile["pantry"]["items"][0]["quantity"] = 0.5
    response = client.post("/v1/grocery-sessions/start", json={
        "artifact_id": artifact_id, "use_pantry": True,
        "items": [{"name": "unrelated food", "quantity": 999}],
    })
    assert response.status_code == 200
    items = response.json()["items"]
    assert [(i["name"], i["quantity"]) for i in items] == [
        ("rice", 0.25), ("beans", 1.5), ("salt to taste", None),
    ]


def test_missing_or_inaccessible_artifact_cannot_start_shopping(workflow):
    client, _, model = workflow
    response = client.post("/v1/grocery-sessions/start", json={"artifact_id": 999, "items": []})
    assert response.status_code == 404
    model.assert_not_called()


def test_legacy_saved_plan_requires_regeneration_instead_of_guessed_quantities(workflow):
    client, _, _ = workflow
    response = client.post("/v1/artifacts", json={
        "artifact_type": "meal_plan", "title": "Older plan", "payload": {"plan_text": "Dinner"},
    })
    assert response.status_code == 200
    assert client.post("/v1/grocery-sessions/start", json={"artifact_id": 12, "items": []}).status_code == 400


@pytest.mark.parametrize("mode,redact", [("routines", False), ("routines", True), ("chores", False)])
def test_family_stream_preserves_native_cards_through_real_agents_and_http(workflow, monkeypatch, mode, redact):
    from gateway.agents import chores_agent, routine_agent

    client, _, _ = workflow
    usage = {"input_tokens": 20, "output_tokens": 20, "total_tokens": 40}
    routine = mode == "routines"
    module = routine_agent if routine else chores_agent
    plan = ({"routine_type": "bedtime", "age_range": "6-8", "search_query": "calm routine"}
            if routine else {"chore_type": "tidying", "frequency": "weekly",
            "time_of_day": "evening", "duration_minutes": 10,
            "week": [{"label": "Monday", "tasks": ["Put toys away", "Wipe the table"]}]})
    monkeypatch.setattr(module, "run_planner_routed", lambda **kw: {
        "text": json.dumps(plan), "usage": usage, "cost_usd": .0001, "meta": {}})
    if redact:
        monkeypatch.setattr(assist, "postcheck", lambda domain, text: {"text": text.replace("555-0100", "[redacted]")})
    if routine:
        monkeypatch.setattr(module, "structured_chat", lambda *a, **kw: {
            "text": json.dumps({"steps": [{"title": "Quiet time", "description": "Sit together calmly." + (" Call 555-0100." if redact else ""),
                                           "duration_minutes": 5}], "tip": ""}),
            "usage": usage, "cost_usd": .0001, "model": "test/model"})
        monkeypatch.setattr(module, "embed_and_retrieve", AsyncMock(return_value=[]))
        monkeypatch.setattr(module, "list_artifacts", lambda **kw: [])
    response = client.post("/v1/assist/stream", json={"goal": "Help our family", "mode": mode})
    assert response.status_code == 200
    stream = list(events(response.text))
    assert not any(e["event"] == "error" for e in stream), stream
    final = next(e["data"] for e in stream if e["event"] == "final")
    name = "routine" if routine else "chores"
    golden = json.loads((Path(__file__).resolve().parents[3] / f"contracts/fixtures/{name}_stream_contract.json").read_text())
    if redact:
        golden["plan_text"] += " Call [redacted]."
        golden["steps"][0]["description"] += " Call [redacted]."
    assert final["plan_text"] == golden["plan_text"]
    if routine:
        assert final["steps"] == golden["steps"]
        assert final["total_duration_minutes"] == golden["total_duration_minutes"]
        assert sum(s["duration_minutes"] for s in final["steps"]) == final["total_duration_minutes"]
        payload = {key: final[key] for key in ("plan_text", "steps", "total_duration_minutes")}
    else:
        assert final["meta"]["days"] == golden["meta"]["days"]
        assert final["meta"]["days"] == final["meta"]["artifact"]["payload"]["days"]
        payload = {"plan_text": final["plan_text"], "days": final["meta"]["days"]}
    saved = client.post("/v1/artifacts", json={
        "artifact_type": "bedtime_routine" if routine else "chore_schedule",
        "title": "Family plan", "payload": payload})
    assert saved.status_code == 200
    assert client.get("/v1/artifacts/12").json()["payload"] == payload
