"""
Tests for GenericParentingAgent.

Validates response structure, empty-profile handling, cost metadata,
and robustness to ambiguous input.
"""
import pytest
from unittest.mock import patch, AsyncMock

from gateway.agents.generic_agent import GenericParentingAgent


def _make_routed_result(text="Some parenting advice."):
    return {
        "text": text,
        "usage": {"input_tokens": 80, "output_tokens": 120, "total_tokens": 200},
        "cost_usd": 0.002,
        "meta": {"routed_model": "gpt-4o-mini", "cache_hit": False},
    }


SAMPLE_PROFILE = {
    "household": {
        "children": [{"name": "Emma", "age": 4}],
    },
    "preferences": {},
}


@pytest.mark.asyncio
async def test_generates_response_for_general_question():
    """Agent returns a text response for a standard parenting question."""
    agent = GenericParentingAgent()

    with patch("gateway.agents.generic_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[
        {"content": "Toddlers benefit from consistent routines.", "meta": {"domain": "behavioral"}},
    ]), \
         patch("gateway.agents.generic_agent.run_synthesis_routed", return_value=_make_routed_result(
             "Consistent routines help toddlers feel safe and secure."
         )), \
         patch("gateway.agents.generic_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="How do I handle toddler tantrums?",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert len(result["text"]) > 0
    assert "consistent" in result["text"].lower()


@pytest.mark.asyncio
async def test_handles_empty_profile():
    """Agent does not crash when profile has no household data."""
    agent = GenericParentingAgent()
    empty_profile = {}

    with patch("gateway.agents.generic_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.generic_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.generic_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="General parenting tips",
            profile=empty_profile,
            context={},
        )

    assert "text" in result
    assert result["cost_usd"] >= 0


@pytest.mark.asyncio
async def test_response_includes_usage_and_cost_metadata():
    """Response must contain usage dict and cost_usd float."""
    agent = GenericParentingAgent()

    with patch("gateway.agents.generic_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.generic_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.generic_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="Tips for potty training",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "usage" in result
    assert "input_tokens" in result["usage"]
    assert "output_tokens" in result["usage"]
    assert isinstance(result["cost_usd"], float)
    assert result["cost_usd"] > 0


@pytest.mark.asyncio
async def test_meta_contains_topics_and_knowledge_count():
    """Meta should report topics and num_knowledge_items from RAG."""
    agent = GenericParentingAgent()

    rag_items = [
        {"content": "Screen time guidelines...", "meta": {"domain": "behavioral"}},
        {"content": "AAP recommends...", "meta": {"domain": "safety"}},
    ]

    with patch("gateway.agents.generic_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=rag_items), \
         patch("gateway.agents.generic_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.generic_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="How much screen time is ok?",
            profile=SAMPLE_PROFILE,
            context={},
        )

    meta = result["meta"]
    assert "topics" in meta
    assert "behavioral" in meta["topics"]
    assert meta["num_knowledge_items"] == 2


@pytest.mark.asyncio
async def test_does_not_crash_on_ambiguous_input():
    """Agent handles vague/ambiguous prompts without raising."""
    agent = GenericParentingAgent()

    with patch("gateway.agents.generic_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.generic_agent.run_synthesis_routed", return_value=_make_routed_result(
             "I'd be happy to help with parenting questions."
         )), \
         patch("gateway.agents.generic_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="help",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert isinstance(result["text"], str)
