"""Migrated family workloads use explicit destinations and complete provider output."""
import json

import httpx
import pytest

from gateway.agents import llm_runtime, routing
from gateway.model_router.task_policy import GPT_OSS, QWEN, policy_for


@pytest.mark.parametrize("intent", ["routines", "chores", "generic"])
@pytest.mark.parametrize("step", ["planner", "synthesis"])
def test_family_policy_ignores_legacy_provider_and_prompt_length(monkeypatch, intent, step):
    for name in ["MODEL_PLANNING", "MODEL_SYNTHESIS", "ROUTING_CHEAP_MODEL", "ROUTING_EXPENSIVE_MODEL"]:
        monkeypatch.setenv(name, "openai/legacy")
    expected = QWEN
    assert routing.choose_model(step, intent, "short") == expected
    assert routing.choose_model(step, intent, "long " * 1000) == expected


@pytest.mark.parametrize("task,variable", [("family_planning", "MODEL_FAMILY_PLANNING"),
                                           ("family_synthesis", "MODEL_FAMILY_SYNTHESIS")])
def test_unreviewed_family_override_fails_before_call_or_cache(monkeypatch, task, variable):
    monkeypatch.setenv(variable, "openai/unreviewed")
    with pytest.raises(ValueError, match="Unsupported model policy"):
        policy_for(task)


def test_family_token_limit_applies_before_cache_or_inference():
    with pytest.raises(ValueError, match="token policy"):
        routing.run_planner_routed("chores", "Synthetic request", "System", 1, max_tokens=900)


@pytest.mark.parametrize("selected,price", [(QWEN, .00000304), (GPT_OSS, .0000042)])
def test_open_text_uses_supported_reasoning_and_actual_catalog_price(monkeypatch, selected, price):
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic-key")
    requests = []
    def provider(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Useful answer"},
                                                     "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 12, "completion_tokens": 4}})
    real = httpx.Client
    monkeypatch.setattr(llm_runtime.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(provider), **kw))
    result = llm_runtime.call_llm_chat(selected, [{"role": "user", "content": "Synthetic request"}])
    if selected == QWEN:
        assert requests[0]["reasoning"] == {"enabled": False}
    else:
        assert "reasoning" not in requests[0]
        assert requests[0]["reasoning_effort"] == "low"
    assert result["cost_usd"] == pytest.approx(price)


@pytest.mark.asyncio
@pytest.mark.parametrize("selected,price", [(QWEN, .00000304), (GPT_OSS, .0000042)])
@pytest.mark.parametrize("failure", [None, "length", "missing_usage", "missing_finish", "provider_error", "http_error", "empty_content"])
async def test_together_stream_has_complete_content_usage_or_explicit_failure(monkeypatch, failure, caplog, selected, price):
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic-key")
    requests = []
    def provider(request):
        requests.append(json.loads(request.content))
        if failure == "http_error":
            return httpx.Response(400, json={"error": {"message": "secret-key private household text"}})
        chunks = [{"choices": [{"delta": {"content": " " if failure == "empty_content" else "Useful answer"}}]}]
        if failure == "provider_error":
            chunks.append({"error": {"message": "secret-key private household text"}})
        if failure != "missing_finish":
            chunks.append({"choices": [{"delta": {}, "finish_reason": "length" if failure == "length" else "stop"}]})
        if failure != "missing_usage":
            chunks.append({"usage": {"prompt_tokens": 12, "completion_tokens": 4}, "choices": []})
        body = "".join("data: " + json.dumps(chunk) + "\n\n" for chunk in chunks) + "data: [DONE]\n\n"
        return httpx.Response(200, text=body)
    real = httpx.AsyncClient
    monkeypatch.setattr(llm_runtime.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(provider), **kw))
    async def collect():
        return [part async for part in llm_runtime.stream_llm_chat(selected, [{"role": "user", "content": "Synthetic"}])]
    if failure:
        with pytest.raises(llm_runtime.ProviderRequestError) as error:
            await collect()
        assert "secret-key" not in str(error.value) + caplog.text
        assert "private household" not in str(error.value) + caplog.text
    else:
        parts = await collect()
        assert "".join(text for text, _ in parts) == "Useful answer"
        assert parts[-1][1]["cost_usd"] == pytest.approx(price)
        assert parts[-1][1]["total_tokens"] == 16
    if selected == QWEN:
        assert requests[0]["reasoning"] == {"enabled": False}
    else:
        assert "reasoning" not in requests[0]
        assert requests[0]["reasoning_effort"] == "low"


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["routines", "chores", "generic"])
@pytest.mark.parametrize("streaming", [False, True])
async def test_actual_family_workflows_preserve_canonical_infant_age(monkeypatch, domain, streaming):
    from unittest.mock import AsyncMock

    from gateway.agents import chores_agent, generic_agent, routine_agent
    modules = {"routines": routine_agent, "chores": chores_agent, "generic": generic_agent}
    classes = {"routines": routine_agent.RoutineAgent, "chores": chores_agent.ChoresAgent,
               "generic": generic_agent.GenericParentingAgent}
    module = modules[domain]
    prompts = []
    usage = {"input_tokens": 20, "output_tokens": 20, "total_tokens": 40}
    def call(model, messages, **kwargs):
        prompts.append(json.dumps(messages))
        if "planning assistant" in messages[0]["content"]:
            plan = ({"routine_type": "bedtime", "age_range": "0", "search_query": "calm routine"}
                    if domain == "routines" else {"chore_type": "tidying", "frequency": "weekly",
                    "time_of_day": "evening", "duration_minutes": 15,
                    "week": [{"label": "Monday", "tasks": ["Adult tidies"]}]})
            text = json.dumps(plan)
        elif kwargs.get("schema_name") == "routine_synthesis":
            text = json.dumps({"steps": [{"title": "Quiet time", "description": "Keep this calm.",
                                           "duration_minutes": 5}], "tip": ""})
        else:
            text = "1. Quiet time: Keep this calm for 5 minutes."
        return {"text": text, "usage": usage, "cost_usd": .0001, "model": model}
    async def stream(model, messages, **kwargs):
        prompts.append(json.dumps(messages))
        yield ("1. Quiet time: Keep this calm for 5 minutes.", None)
        yield ("", {**usage, "cost_usd": .0001})
    monkeypatch.setenv("CACHE_ENABLE", "false")
    monkeypatch.setattr(llm_runtime, "call_llm_chat", call)
    if hasattr(module, "stream_llm_chat"):
        monkeypatch.setattr(module, "stream_llm_chat", stream)
    if hasattr(module, "embed_and_retrieve"):
        monkeypatch.setattr(module, "embed_and_retrieve", AsyncMock(return_value=[]))
    if hasattr(module, "list_artifacts"):
        monkeypatch.setattr(module, "list_artifacts", lambda **kwargs: [])
    profile = {"household": {"adults": 0, "kids": [{"age_years": 0}]}}
    arguments = {"user_id": 1, "prompt": "Help us at home", "profile": profile, "context": {}}
    if streaming:
        results = [result async for _, result in classes[domain]().run_streaming(**arguments) if result]
        assert len(results) == 1
        result = results[0]
    else:
        result = await classes[domain]().run(**arguments)
    assert result["text"]
    assert any("[0]" in prompt for prompt in prompts)
    assert profile == {"household": {"adults": 0, "kids": [{"age_years": 0}]}}


def test_routine_parser_does_not_turn_a_clock_heading_into_a_five_minute_step():
    from gateway.agents.routine_agent import _extract_steps_from_text
    text = "**Bedtime (Finish by 20:00)**\n1️⃣ Storytime (10 min): Read quietly.\n2️⃣ Cuddle (5 min): End calmly."
    steps = _extract_steps_from_text(text)
    assert len(steps) == 2
    assert [step["duration_minutes"] for step in steps] == [10, 5]
    assert [step["title"] for step in steps] == ["Storytime (10 min)", "Cuddle (5 min)"]


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["routines", "chores"])
@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize("text", ['{}', 'null', 'not JSON'])
async def test_invalid_planning_cannot_become_a_successful_artifact(monkeypatch, domain, streaming, text):
    from unittest.mock import MagicMock

    from gateway.agents import chores_agent, routine_agent
    module, agent = ((routine_agent, routine_agent.RoutineAgent()) if domain == "routines"
                     else (chores_agent, chores_agent.ChoresAgent()))
    synthesis = MagicMock()
    monkeypatch.setattr(module, "run_planner_routed", lambda **kw: {"text": text})
    if hasattr(module, "run_synthesis_routed"):
        monkeypatch.setattr(module, "run_synthesis_routed", synthesis)
    arguments = {"user_id": 1, "prompt": "Synthetic request", "profile": {}, "context": {}}
    with pytest.raises(ValueError, match="plan could not be validated"):
        if streaming:
            assert [chunk async for chunk in agent.run_streaming(**arguments)] == []
        else:
            await agent.run(**arguments)
    synthesis.assert_not_called()


def test_chore_plans_reject_non_runnable_task_data():
    from gateway.agents.chores_agent import ChorePlanning
    with pytest.raises(ValueError):
        ChorePlanning.model_validate({"chore_type": "tidying", "frequency": "daily", "time_of_day": "evening",
                                      "duration_minutes": 1, "week": [{"label": "Monday", "tasks": ["A", "B"]}]})


def test_routine_clock_math_and_cards_share_validated_durations():
    from gateway.agents.routine_agent import RoutineGuide, _render_guide
    guide = RoutineGuide.model_validate({"steps": [
        {"title": "Story", "description": "Read quietly.", "duration_minutes": 10},
        {"title": "Cuddle", "description": "Share a hug.", "duration_minutes": 5}], "tip": ""})
    text, steps = _render_guide(guide, "Finish at 20:00")
    assert text.endswith("19:45 → 20:00 · 15 min")
    assert sum(step["duration_minutes"] for step in steps) == 15
    assert all(step["title"] in text and step["description"] in text for step in steps)
    text, _ = _render_guide(guide, "Finish at 00:05")
    assert text.endswith("23:50 → 00:05 · 15 min")
    text, _ = _render_guide(guide, "Finish at 8:00 PM")
    assert text.endswith("19:45 → 20:00 · 15 min")
    text, _ = _render_guide(guide, "Make a routine", "8:30 PM")
    assert text.endswith("20:15 → 20:30 · 15 min")
    text, _ = _render_guide(guide, "Make a quiet routine")
    assert "→" not in text
    text, _ = _render_guide(guide, "Start at 19:30", "20:00")
    assert "→" not in text


@pytest.mark.parametrize("duration,description", [(0, "Read"), (-5, "Read"), (1, "Start at 20:15"), (1, "Start at 20 ∶ 15")])
def test_invalid_model_durations_and_clock_arithmetic_never_reach_cards(duration, description):
    from gateway.agents.routine_agent import RoutineGuide
    with pytest.raises(ValueError):
        RoutineGuide.model_validate({"steps": [{"title": "Story", "description": description,
                                               "duration_minutes": duration}], "tip": ""})


def test_chore_visible_text_and_native_cards_share_exact_tasks_and_duration():
    from gateway.agents.chores_agent import _schedule_result
    plan = {"chore_type": "tidying", "frequency": "daily", "time_of_day": "evening", "duration_minutes": 20,
            "week": [{"label": "Monday", "tasks": ["Toys", "Books", "Clothes"]}]}
    result = _schedule_result(plan, {"usage": {"total_tokens": 10}, "cost_usd": .001})
    payload = result["meta"]["artifact"]["payload"]
    assert result["text"] == payload["plan_text"]
    tasks = payload["days"][0]["tasks"]
    assert sum(task["duration_minutes"] for task in tasks) == 20
    assert all(task["title"] in result["text"] for task in tasks)
    assert result["cost_usd"] == .001


@pytest.mark.parametrize("title,description", [(" ", "Read"), ("Story", " ")])
def test_whitespace_routine_fields_cannot_become_runnable_cards(title, description):
    from gateway.agents.routine_agent import RoutineGuide
    with pytest.raises(ValueError):
        RoutineGuide.model_validate({"steps": [{"title": title, "description": description,
                                               "duration_minutes": 5}], "tip": ""})


def test_whitespace_chore_day_cannot_become_a_saved_card():
    from gateway.agents.chores_agent import ChorePlanning
    with pytest.raises(ValueError):
        ChorePlanning.model_validate({"chore_type": "tidying", "frequency": "daily", "time_of_day": "evening",
                                      "duration_minutes": 5, "week": [{"label": " ", "tasks": ["Toys"]}]})
