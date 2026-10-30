"""Provider/configuration failures must never become fake successful output."""

import sys
from unittest.mock import AsyncMock, MagicMock

import pytest

from gateway.model_router import router
from gateway.model_router.enhanced_router import EnhancedModelRouter
from gateway.safety import moderation


@pytest.mark.asyncio
async def test_primary_failure_does_not_send_data_to_implicit_fallback(monkeypatch):
    logger = MagicMock()
    sentry = MagicMock()
    monkeypatch.setattr(router, "logger", logger)
    monkeypatch.setitem(sys.modules, "sentry_sdk", sentry)
    client = MagicMock()
    client.generate = AsyncMock(side_effect=ValueError("private household text and secret-key"))
    openai = MagicMock(return_value=client)
    others = [MagicMock() for _ in range(3)]
    monkeypatch.setattr(router, "OpenAIClient", openai)
    for name, factory in zip(["AnthropicClient", "GroqClient", "OSSClient"], others):
        monkeypatch.setattr(router, name, factory)
    instance = router.ModelRouter()
    with pytest.raises(RuntimeError, match="Configured model request failed") as error:
        await instance.generate(router.GenerateParams(prompt="Synthetic input", model_hint="openai/test"))
    client.generate.assert_awaited_once()
    for factory in others:
        factory.assert_not_called()
    assert "secret-key" not in str(error.value) + str(logger.mock_calls) + str(sentry.mock_calls)
    sentry.capture_exception.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("parameters,allowed,error", [
    ({"model_hint": "unknown/test"}, None, RuntimeError),
    ({"model_hint": "openai/test", "budget_cents": 0}, None, ValueError),
    ({"model_hint": "openai/test"}, [], ValueError),
])
async def test_invalid_or_disallowed_request_cannot_return_stub(parameters, allowed, error):
    instance = router.ModelRouter()
    with pytest.raises(error):
        await instance.generate(router.GenerateParams(prompt="Synthetic input", **parameters), allowed_models=allowed)
    assert instance.models_used == {}
    assert instance.total_tokens == 0


@pytest.mark.asyncio
async def test_exhausted_explicit_chain_raises_and_omits_provider_error_body(monkeypatch):
    from gateway.model_router import enhanced_router
    logger = MagicMock()
    monkeypatch.setattr(enhanced_router, "logger", logger)
    instance = EnhancedModelRouter()
    instance._gen_once = AsyncMock(side_effect=RuntimeError("secret-key private household text"))
    with pytest.raises(RuntimeError, match="Configured model chain is unavailable"):
        await instance.generate_with_config("meal_planner", "planning",
            router.GenerateParams(prompt="Synthetic request", budget_cents=100), profile={})
    assert "secret-key" not in str(logger.mock_calls)


def test_safety_rejection_does_not_log_user_prompt(monkeypatch):
    from fastapi import HTTPException
    logger = MagicMock()
    monkeypatch.setattr(moderation, "logger", logger)
    monkeypatch.setenv("SAFETY_ENABLE", "true")
    with pytest.raises(HTTPException):
        moderation.ensure_safe_prompt("prescribe medication for synthetic private child")
    logger.warn.assert_called_once_with("safety_block", reason="medical_content")
