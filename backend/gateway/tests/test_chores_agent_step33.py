"""
Test ChoresAgent artifact generation for Step 33.

Validates that ChoresAgent returns structured chore_schedule artifacts.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.chores_agent import ChoresAgent


# Mock planning response (from run_planner_routed)
MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "chore_type": "cleaning",
        "frequency": "weekly",
        "time_of_day": "morning",
        "duration_minutes": 30,
        "week": [
            {"label": "Monday", "tasks": ["Vacuum living room", "Pick up toys"]},
            {"label": "Wednesday", "tasks": ["Wipe kitchen counters"]}
        ]
    }),
    "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
    "cost_usd": 0.001,
    "meta": {}
}


# Mock synthesis response (from run_synthesis_routed)
MOCK_SYNTHESIS_RESPONSE = {
    "text": "Here is your weekly chore schedule for the family. On Monday, you'll vacuum the living room and pick up toys. On Wednesday, wipe down the kitchen counters.",
    "usage": {"input_tokens": 200, "output_tokens": 100, "total_tokens": 300},
    "cost_usd": 0.002,
    "meta": {}
}


@pytest.mark.asyncio
async def test_chores_agent_returns_artifact():
    """Test that ChoresAgent returns a structured chore_schedule artifact."""
    agent = ChoresAgent()

    # Simple chore request
    prompt = "Create a weekly chore schedule for our family"

    # Minimal profile
    profile = {
        "household": {
            "adults": 2,
            "children": [{"age": 8}],
        },
        "schedule": {},
    }

    context = {}

    # Mock both the planner and synthesis LLM calls
    with patch("gateway.agents.chores_agent.run_planner_routed") as mock_planner:
        with patch("gateway.agents.chores_agent.run_synthesis_routed") as mock_synthesis:
            mock_planner.return_value = MOCK_PLANNING_RESPONSE
            mock_synthesis.return_value = MOCK_SYNTHESIS_RESPONSE

            result = await agent.run(
                user_id=1,
                prompt=prompt,
                profile=profile,
                context=context,
            )

            # Verify response structure
            assert "text" in result
            assert "usage" in result
            assert "cost_usd" in result
            assert "meta" in result

            # Verify meta contains artifact
            meta = result["meta"]
            assert "artifact" in meta
            assert meta["artifact"]["type"] == "chore_schedule"

            # Verify artifact payload
            payload = meta["artifact"]["payload"]
            assert "plan_text" in payload
            assert "days" in payload

            # Verify days array is non-empty
            days = payload["days"]
            assert isinstance(days, list)
            assert len(days) > 0, "Should have at least one day"

            # Verify each day has required structure
            for day in days:
                assert "label" in day
                assert "tasks" in day
                assert isinstance(day["tasks"], list)
                assert len(day["tasks"]) > 0, "Each day should have at least one task"

                # Verify each task has required fields
                for task in day["tasks"]:
                    assert "title" in task
                    assert "assignee" in task  # Can be None
                    assert "duration_minutes" in task  # Can be None
                    assert "kid_friendly" in task  # Can be None


@pytest.mark.asyncio
async def test_chores_agent_artifact_payload_shape():
    """Test that the artifact payload matches the expected schema."""
    agent = ChoresAgent()

    prompt = "Help me organize weekly household chores"
    profile = {"household": {"adults": 2}, "schedule": {}}
    context = {}

    # Mock both the planner and synthesis LLM calls
    with patch("gateway.agents.chores_agent.run_planner_routed") as mock_planner:
        with patch("gateway.agents.chores_agent.run_synthesis_routed") as mock_synthesis:
            mock_planner.return_value = MOCK_PLANNING_RESPONSE
            mock_synthesis.return_value = MOCK_SYNTHESIS_RESPONSE

            result = await agent.run(
                user_id=1,
                prompt=prompt,
                profile=profile,
                context=context,
            )

            payload = result["meta"]["artifact"]["payload"]

            # Verify plan_text is a string
            assert isinstance(payload["plan_text"], str)
            assert len(payload["plan_text"]) > 0

            # Verify days array structure
            days = payload["days"]
            for day in days:
                # Verify day label is a string
                assert isinstance(day["label"], str)

                # Verify tasks array
                tasks = day["tasks"]
                for task in tasks:
                    assert isinstance(task["title"], str)
                    assert task["assignee"] is None or isinstance(task["assignee"], str)
                    assert task["duration_minutes"] is None or isinstance(task["duration_minutes"], int)
                    assert task["kid_friendly"] is None or isinstance(task["kid_friendly"], bool)


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_chores_agent_returns_artifact())
    asyncio.run(test_chores_agent_artifact_payload_shape())
    print("✅ All ChoresAgent tests passed!")
