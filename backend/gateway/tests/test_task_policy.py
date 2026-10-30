"""Policy dispatch and lazy provider initialization without external requests."""

from unittest.mock import MagicMock

import httpx
import pytest

from gateway.agents import llm_runtime
from gateway.model_router import router
from gateway.model_router.task_policy import QWEN, policy_for, structured_chat


@pytest.mark.parametrize("variable", ["MODEL_MEMORY_EXTRACTION", "MODEL_MEAL_SELECTION"])
@pytest.mark.parametrize("model", ["", "openai/gpt-4o-mini", "together/retired", "unknown/model"])
def test_unreviewed_model_does_not_fall_back(monkeypatch, variable, model):
    monkeypatch.setenv(variable, model)
    task = "memory_extraction" if "MEMORY" in variable else "meal_selection"
    with pytest.raises(ValueError, match="Unsupported model policy"):
        policy_for(task)


def test_memory_policy_reaches_together_with_named_schema_and_deadline(monkeypatch):
    monkeypatch.delenv("MODEL_MEMORY_EXTRACTION", raising=False)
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
    assert args.kwargs["json"]["model"] == "Qwen/Qwen3.5-9B"
    assert args.kwargs["json"]["response_format"]["json_schema"] == {
        "name": "memory_extraction", "schema": schema,
    }
    assert args.kwargs["json"]["reasoning"] == {"enabled": False}
    assert client.call_args.kwargs["timeout"] == 30
    assert result["model"] == QWEN
    assert result["text"] == '{"facts":[]}'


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
