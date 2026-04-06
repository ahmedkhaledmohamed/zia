"""Shared test fixtures for gateway tests."""
import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_db():
    """Mock SQLAlchemy session."""
    return MagicMock()


@pytest.fixture
def mock_llm_response():
    """Factory for mocking LLM responses."""
    def _make(content="Test response", model="gpt-4o-mini"):
        mock = MagicMock()
        mock.content = content
        mock.model = model
        mock.usage = {"total_tokens": 100}
        return mock
    return _make


@pytest.fixture
def sample_profile():
    """Standard test profile with 2 kids, peanut allergy."""
    return {
        "user_id": 1,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Emma", "age_years": 4, "dietary_restrictions": ["peanuts"]},
                {"name": "Jake", "age_years": 7, "dietary_restrictions": []}
            ],
            "children": [
                {"name": "Emma", "age": 4, "dietary_restrictions": ["peanuts"]},
                {"name": "Jake", "age": 7, "dietary_restrictions": []}
            ],
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts"],
                "preferred_cuisines": ["italian", "mexican"]
            },
            "notifications": {
                "quiet_start": "21:30",
                "quiet_end": "07:00"
            },
            "schedule": {
                "preferred_bedtime": "19:30"
            }
        },
        "pantry": {"items": {"produce": ["tomatoes", "onions"], "protein": ["chicken"]}}
    }


@pytest.fixture
def sample_profile_multi_allergy():
    """Profile with multiple simultaneous allergies."""
    return {
        "user_id": 2,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Lily", "age_years": 5, "dietary_restrictions": ["peanuts", "milk", "eggs"]},
            ],
            "children": [
                {"name": "Lily", "age": 5, "dietary_restrictions": ["peanuts", "milk", "eggs"]},
            ],
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts", "milk", "eggs"],
                "preferred_cuisines": ["mediterranean"]
            },
        },
        "pantry": {"items": {}},
    }


@pytest.fixture
def sample_profile_no_allergies():
    """Profile with no allergies at all."""
    return {
        "user_id": 3,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Sam", "age_years": 6, "dietary_restrictions": []},
            ],
            "children": [
                {"name": "Sam", "age": 6, "dietary_restrictions": []},
            ],
        },
        "preferences": {
            "diet": {
                "allergies": [],
                "preferred_cuisines": ["japanese"]
            },
        },
        "pantry": {"items": {}},
    }
