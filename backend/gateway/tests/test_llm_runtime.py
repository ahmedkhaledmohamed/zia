"""
Tests for gateway.agents.llm_runtime module.

Validates LLM call dispatching (OpenAI vs Anthropic), run_planner,
run_synthesis, and embed_and_retrieve wrapper functions.
"""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from gateway.agents.llm_runtime import (
    ProviderRequestError,
    call_llm_chat,
    embed_and_retrieve,
    run_planner,
    run_synthesis,
)

MOCK_OPENAI_RESPONSE = {
    "choices": [{"message": {"content": "Test OpenAI response"}}],
    "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
}

MOCK_ANTHROPIC_RESPONSE = {
    "content": [{"text": "Test Anthropic response"}],
    "usage": {"input_tokens": 40, "output_tokens": 25},
}

SAMPLE_MESSAGES = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Hello"},
]


class TestCallLlmChat:
    """Tests for call_llm_chat dispatcher."""

    def test_openai_model_returns_valid_response(self):
        """OpenAI model calls produce text, usage, and cost_usd."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = MOCK_OPENAI_RESPONSE
        mock_resp.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.return_value = mock_resp

        with patch("gateway.agents.llm_runtime.httpx.Client", return_value=mock_client), \
             patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            result = call_llm_chat("openai/gpt-4o-mini", SAMPLE_MESSAGES)

        assert result["text"] == "Test OpenAI response"
        assert result["usage"]["input_tokens"] == 50
        assert result["usage"]["output_tokens"] == 30
        assert result["usage"]["total_tokens"] == 80
        assert result["cost_usd"] > 0

    def test_anthropic_model_returns_valid_response(self):
        """Anthropic model calls produce text, usage, and cost_usd."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = MOCK_ANTHROPIC_RESPONSE
        mock_resp.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.return_value = mock_resp

        with patch("gateway.agents.llm_runtime.httpx.Client", return_value=mock_client), \
             patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            result = call_llm_chat("anthropic/claude-3-5-sonnet-latest", SAMPLE_MESSAGES)

        assert result["text"] == "Test Anthropic response"
        assert result["usage"]["input_tokens"] == 40
        assert result["usage"]["output_tokens"] == 25
        assert result["usage"]["total_tokens"] == 65
        assert result["cost_usd"] > 0

    def test_unknown_provider_raises_error(self):
        """Unknown model provider should raise ValueError."""
        with pytest.raises(ValueError, match="Unknown model provider"):
            call_llm_chat("unsupported/test-model", SAMPLE_MESSAGES)

    @pytest.mark.parametrize("status,detail,reason", [
        (400, "Model does not exist", "model_unavailable"),
        (400, "Input exceeds maximum context length", "context_length_exceeded"),
        (400, "Unsupported parameter temperature", "unsupported_parameter"),
        (402, "Insufficient credit balance", "insufficient_credit"),
        (500, "Internal server error", "request_rejected"),
    ])
    def test_provider_failure_logs_only_safe_diagnostic(self, status, detail, reason, caplog):
        response = httpx.Response(status, json={"error": {
            "message": detail + "; private household prompt; secret-key",
        }}, request=httpx.Request("POST", "https://api.together.xyz/v1/chat/completions"))
        with patch("gateway.agents.llm_runtime.httpx.Client") as client, \
             patch.dict("os.environ", {"TOGETHER_API_KEY": "secret-key"}):
            client.return_value.__enter__.return_value.post.return_value = response
            with pytest.raises(ProviderRequestError) as error:
                call_llm_chat("together/test/model", SAMPLE_MESSAGES)

        diagnostic = json.loads(caplog.records[-1].message)
        assert diagnostic == {"event": "llm_request_rejected", "provider": "together",
                              "model": "test/model", "status_code": status, "reason": reason}
        assert "secret-key" not in caplog.text + str(error.value)
        assert "private household prompt" not in caplog.text + str(error.value)

    def test_together_success_uses_configured_model_and_preserves_response(self):
        response = httpx.Response(200, json=MOCK_OPENAI_RESPONSE,
                                  request=httpx.Request("POST", "https://api.together.xyz/v1/chat/completions"))
        with patch("gateway.agents.llm_runtime.httpx.Client") as client, \
             patch.dict("os.environ", {"TOGETHER_API_KEY": "test-key"}):
            post = client.return_value.__enter__.return_value.post
            post.return_value = response
            result = call_llm_chat("together/test/model", SAMPLE_MESSAGES)
        assert result["text"] == "Test OpenAI response"
        assert post.call_args.kwargs["json"]["model"] == "test/model"

    def test_qwen_meal_request_enforces_schema_without_reasoning(self):
        schema = {"type": "object", "properties": {"meals": {"type": "array"}}}
        response = httpx.Response(200, json=MOCK_OPENAI_RESPONSE,
                                  request=httpx.Request("POST", "https://api.together.xyz/v1/chat/completions"))
        with patch("gateway.agents.llm_runtime.httpx.Client") as client, \
             patch.dict("os.environ", {"TOGETHER_API_KEY": "test-key"}):
            post = client.return_value.__enter__.return_value.post
            post.return_value = response
            call_llm_chat("together/Qwen/Qwen3.5-9B", SAMPLE_MESSAGES, response_schema=schema)
        payload = post.call_args.kwargs["json"]
        assert payload["model"] == "Qwen/Qwen3.5-9B"
        assert payload["response_format"] == {
            "type": "json_schema", "json_schema": {"name": "meal_selection", "schema": schema},
        }
        assert payload["reasoning"] == {"enabled": False}


class TestRunPlanner:
    """Tests for run_planner helper."""

    def test_returns_valid_response_structure(self):
        """run_planner wraps call_llm_chat with low temperature."""
        mock_result = {
            "text": '{"routine_type": "bedtime"}',
            "usage": {"input_tokens": 20, "output_tokens": 10, "total_tokens": 30},
            "cost_usd": 0.0001,
        }

        with patch("gateway.agents.llm_runtime.call_llm_chat", return_value=mock_result) as mock_call:
            result = run_planner("openai/gpt-4o-mini", "system prompt", "user prompt")

        assert result["text"] == '{"routine_type": "bedtime"}'
        assert result["usage"]["total_tokens"] == 30
        assert result["cost_usd"] == pytest.approx(0.0001)

        # Verify low temperature for planning
        call_args = mock_call.call_args
        assert call_args[1]["temperature"] == 0.1

    def test_handles_empty_inputs(self):
        """run_planner works with minimal inputs."""
        mock_result = {
            "text": "{}",
            "usage": {"input_tokens": 5, "output_tokens": 2, "total_tokens": 7},
            "cost_usd": 0.00001,
        }

        with patch("gateway.agents.llm_runtime.call_llm_chat", return_value=mock_result):
            result = run_planner("openai/gpt-4o-mini", "", "")

        assert "text" in result
        assert "usage" in result
        assert "cost_usd" in result


class TestRunSynthesis:
    """Tests for run_synthesis helper."""

    def test_returns_valid_response_with_metadata(self):
        """run_synthesis wraps call_llm_chat with higher temperature and penalties."""
        mock_result = {
            "text": "Here is your bedtime routine for the family.",
            "usage": {"input_tokens": 100, "output_tokens": 80, "total_tokens": 180},
            "cost_usd": 0.001,
        }

        with patch("gateway.agents.llm_runtime.call_llm_chat", return_value=mock_result) as mock_call:
            result = run_synthesis("openai/gpt-4o", "system", "user")

        assert result["text"] == "Here is your bedtime routine for the family."
        assert result["usage"]["total_tokens"] == 180
        assert result["cost_usd"] == pytest.approx(0.001)

        # Verify higher temperature and penalties for synthesis
        call_args = mock_call.call_args
        assert call_args[1]["temperature"] == 0.7
        assert call_args[1]["frequency_penalty"] == 0.5
        assert call_args[1]["presence_penalty"] == 0.3

    def test_handles_empty_inputs(self):
        """run_synthesis works with minimal inputs."""
        mock_result = {
            "text": "General advice.",
            "usage": {"input_tokens": 5, "output_tokens": 3, "total_tokens": 8},
            "cost_usd": 0.00001,
        }

        with patch("gateway.agents.llm_runtime.call_llm_chat", return_value=mock_result):
            result = run_synthesis("openai/gpt-4o-mini", "", "")

        assert "text" in result
        assert "usage" in result
        assert "cost_usd" in result


class TestEmbedAndRetrieve:
    """Tests for embed_and_retrieve RAG wrapper."""

    @pytest.mark.asyncio
    async def test_meal_planning_domain_uses_recipe_search(self):
        """Domain 'meal_planning' should call search_recipes."""
        mock_router = MagicMock()
        mock_router.embed = AsyncMock(return_value=[[0.1, 0.2, 0.3]])

        mock_results = [{"meta": {"title": "Pasta"}, "distance": 0.1}]

        with patch("gateway.agents.llm_runtime.ModelRouter", return_value=mock_router), \
             patch("gateway.agents.llm_runtime.search_recipes", return_value=mock_results) as mock_search:
            results = await embed_and_retrieve("pasta dinner", k=5, domain="meal_planning")

        mock_search.assert_called_once()
        assert len(results) == 1
        assert results[0]["meta"]["title"] == "Pasta"

    @pytest.mark.asyncio
    async def test_routines_domain_uses_knowledge_search(self):
        """Domain 'routines' should call search_knowledge with kind filter."""
        mock_router = MagicMock()
        mock_router.embed = AsyncMock(return_value=[[0.1, 0.2, 0.3]])

        mock_results = [{"content": "Bedtime tips", "distance": 0.2}]

        with patch("gateway.agents.llm_runtime.ModelRouter", return_value=mock_router), \
             patch("gateway.agents.llm_runtime.search_knowledge", return_value=mock_results) as mock_search:
            results = await embed_and_retrieve("bedtime routine", k=4, domain="routines")

        mock_search.assert_called_once()
        call_kwargs = mock_search.call_args
        assert call_kwargs[1]["kind"] == "routines"

    @pytest.mark.asyncio
    async def test_no_domain_uses_search_all(self):
        """No domain filter should call search_all."""
        mock_router = MagicMock()
        mock_router.embed = AsyncMock(return_value=[[0.1, 0.2, 0.3]])

        with patch("gateway.agents.llm_runtime.ModelRouter", return_value=mock_router), \
             patch("gateway.agents.llm_runtime.search_all", return_value=[]) as mock_search:
            results = await embed_and_retrieve("general parenting", k=3, domain=None)

        mock_search.assert_called_once()
        assert results == []
