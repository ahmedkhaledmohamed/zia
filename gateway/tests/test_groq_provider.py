"""Tests for the Groq provider."""

import os
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run(coro):
    """Run an async coroutine synchronously."""
    return asyncio.get_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestGroqClientInit:
    """Groq provider initialises correctly."""

    @patch("gateway.model_router.providers.groq.AsyncOpenAI")
    def test_init_with_explicit_key(self, mock_openai):
        from gateway.model_router.providers.groq import GroqClient

        GroqClient(api_key="test-key-123")
        mock_openai.assert_called_once_with(
            api_key="test-key-123",
            base_url="https://api.groq.com/openai/v1",
        )

    @patch("gateway.model_router.providers.groq.AsyncOpenAI")
    def test_init_from_env_var(self, mock_openai, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "env-key-456")
        from gateway.model_router.providers.groq import GroqClient

        GroqClient()
        mock_openai.assert_called_once_with(
            api_key="env-key-456",
            base_url="https://api.groq.com/openai/v1",
        )

    def test_missing_api_key_raises(self, monkeypatch):
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
        from gateway.model_router.providers.groq import GroqClient

        with pytest.raises(ValueError, match="GROQ_API_KEY"):
            GroqClient()


class TestGroqGenerate:
    """generate() calls the correct URL and returns expected format."""

    @patch("gateway.model_router.providers.groq.AsyncOpenAI")
    def test_generate_calls_openai_compatible_endpoint(self, mock_openai, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "test-key")
        from gateway.model_router.providers.groq import GroqClient

        GroqClient()

        # Verify the constructor was called with the correct Groq base URL
        call_kwargs = mock_openai.call_args[1]
        assert "api.groq.com" in call_kwargs["base_url"]
        assert "/openai/v1" in call_kwargs["base_url"]

    def test_generate_returns_correct_format(self, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "test-key")
        from gateway.model_router.providers.groq import GroqClient

        client = GroqClient()

        # Mock the underlying OpenAI client
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Hello from Groq!"
        mock_response.usage = MagicMock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15

        client.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = _run(client.generate(
            model="llama-3.3-70b-versatile",
            system="You are helpful.",
            prompt="Hi",
            max_tokens=100,
            temperature=0.3,
        ))

        assert result["provider"] == "groq"
        assert result["model"] == "llama-3.3-70b-versatile"
        assert result["output_text"] == "Hello from Groq!"
        assert result["usage"]["prompt_tokens"] == 10
        assert result["usage"]["completion_tokens"] == 5
        assert result["usage"]["total_tokens"] == 15


class TestGroqRateLimit:
    """Handles 429 rate-limit errors with backoff."""

    def test_retries_on_rate_limit(self, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "test-key")

        # The conftest stubs `openai` with MagicMock, so RateLimitError in
        # groq.py is a MagicMock (not a real exception class).  We create a
        # real exception subclass and patch it into the groq module so the
        # `except RateLimitError` clause works correctly.
        class _FakeRateLimitError(Exception):
            """Stand-in for openai.RateLimitError in tests."""

        import gateway.model_router.providers.groq as groq_mod
        monkeypatch.setattr(groq_mod, "RateLimitError", _FakeRateLimitError)

        with patch("gateway.model_router.providers.groq.AsyncOpenAI"):
            from gateway.model_router.providers.groq import GroqClient

            client = GroqClient()

            # First call raises 429, second succeeds
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = "Success after retry"
            mock_response.usage = MagicMock()
            mock_response.usage.prompt_tokens = 5
            mock_response.usage.completion_tokens = 3
            mock_response.usage.total_tokens = 8

            call_count = 0

            async def mock_create(**kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    raise _FakeRateLimitError("Rate limit exceeded")
                return mock_response

            client.client.chat.completions.create = mock_create
            # Speed up test by reducing backoff
            client.RETRY_DELAY_S = 0.01

            result = _run(client.generate(
                model="llama-3.3-70b-versatile",
                system=None,
                prompt="test",
                max_tokens=50,
                temperature=0.2,
            ))

            assert call_count == 2
            assert result["output_text"] == "Success after retry"


class TestGroqStreaming:
    """Streaming support works with Groq's OpenAI-compatible format."""

    def test_stream_llm_chat_dispatches_groq(self, monkeypatch):
        """stream_llm_chat recognises groq/ prefix and dispatches correctly."""
        monkeypatch.setenv("GROQ_API_KEY", "test-key")
        from gateway.agents.llm_runtime import stream_llm_chat

        # Patch the underlying stream_groq_chat to avoid real HTTP calls
        tokens = [("Hello", None), (" world", None), ("", {"input_tokens": 5, "output_tokens": 2, "total_tokens": 7, "cost_usd": 0.0})]

        async def fake_stream(*args, **kwargs):
            for t in tokens:
                yield t

        with patch("gateway.agents.llm_runtime.stream_groq_chat", side_effect=fake_stream):
            collected = []

            async def _collect():
                async for item in stream_llm_chat(
                    "groq/llama-3.3-70b-versatile",
                    [{"role": "user", "content": "hi"}],
                ):
                    collected.append(item)

            _run(_collect())

        assert len(collected) == 3
        assert collected[0][0] == "Hello"
        assert collected[2][1]["cost_usd"] == 0.0
