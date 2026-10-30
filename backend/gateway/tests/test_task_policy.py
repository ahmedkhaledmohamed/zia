"""Policy dispatch and lazy provider initialization without external requests."""

from unittest.mock import MagicMock

import httpx
import pytest

from gateway.agents import llm_runtime
from gateway.model_router import router
from gateway.model_router.task_policy import MEMORY_CANDIDATE, QWEN, policy_for, structured_chat


@pytest.mark.parametrize("variable", ["MODEL_MEMORY_EXTRACTION", "MODEL_MEAL_SELECTION"])
@pytest.mark.parametrize("model", ["", "openai/gpt-4o-mini", "together/retired", "unknown/model"])
def test_unreviewed_model_does_not_fall_back(monkeypatch, variable, model):
    monkeypatch.setenv(variable, model)
    task = "memory_extraction" if "MEMORY" in variable else "meal_selection"
    with pytest.raises(ValueError, match="Unsupported model policy"):
        policy_for(task)


@pytest.mark.parametrize("selected,expected_cost", [(QWEN, .00000304), (MEMORY_CANDIDATE, .0000042)])
def test_memory_policy_reaches_together_with_named_schema_and_deadline(monkeypatch, selected, expected_cost):
    monkeypatch.setenv("MODEL_MEMORY_EXTRACTION", selected)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic-key")
    schema = {"type": "object", "properties": {"facts": {"type": "array"}}}
    response = httpx.Response(200, json={
        "choices": [{"message": {"content": '{"facts":[]}'}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 4},
    }, request=httpx.Request("POST", "https://api.together.xyz/v1/chat/completions"))
    client = MagicMock()
    client.return_value.__enter__.return_value.post.return_value = response
    monkeypatch.setattr(llm_runtime.httpx, "Client", client)
    result = structured_chat("memory_extraction", [{"role": "user", "content": "Hello"}], schema)
    args = client.return_value.__enter__.return_value.post.call_args
    assert args.args == ("https://api.together.xyz/v1/chat/completions",)
    assert args.kwargs["json"]["model"] == selected.split("/", 1)[1]
    assert args.kwargs["json"]["response_format"]["json_schema"] == {
        "name": "memory_extraction", "schema": schema,
    }
    if selected == QWEN:
        assert args.kwargs["json"]["reasoning"] == {"enabled": False}
        assert "reasoning_effort" not in args.kwargs["json"]
    else:
        assert "reasoning" not in args.kwargs["json"]
        assert args.kwargs["json"]["reasoning_effort"] == "low"
        assert args.kwargs["json"]["max_tokens"] == 2000
    assert client.call_args.kwargs["timeout"] == 30
    assert result["model"] == selected
    assert result["text"] == '{"facts":[]}'
    assert result["cost_usd"] == pytest.approx(expected_cost)


def test_larger_candidate_is_scoped_to_memory_only(monkeypatch):
    monkeypatch.setenv("MODEL_MEMORY_EXTRACTION", MEMORY_CANDIDATE)
    assert policy_for("memory_extraction").model == MEMORY_CANDIDATE
    monkeypatch.setenv("MODEL_MEAL_SELECTION", MEMORY_CANDIDATE)
    with pytest.raises(ValueError, match="Unsupported model policy"):
        policy_for("meal_selection")


def test_router_initialization_does_not_construct_unused_clients(monkeypatch):
    clients = [MagicMock(side_effect=RuntimeError("Unrelated client constructed")) for _ in range(3)]
    for name, client in zip(["OpenAIClient", "AnthropicClient", "OSSClient"], clients):
        monkeypatch.setattr(router, name, client)
    instance = router.ModelRouter()
    for client in clients:
        client.assert_not_called()
    with pytest.raises(RuntimeError, match="Unrelated client constructed"):
        _ = instance.openai
    clients[0].assert_called_once()
    clients[1].assert_not_called()
    clients[2].assert_not_called()
