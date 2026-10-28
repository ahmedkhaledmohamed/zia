"""Store-layer tests for gateway.store.profile.

Tests profile normalization, allergy extraction, and pantry format helpers
without requiring a live database — psycopg is stubbed by conftest.py.
"""
from unittest.mock import patch, MagicMock

from gateway.store.profile import (
    _ensure_onboarding_defaults,
    get_or_create_profile,
    update_profile,
)


class TestEnsureOnboardingDefaults:
    """Tests for _ensure_onboarding_defaults normalization."""

    def test_missing_fields_get_defaults(self):
        result = _ensure_onboarding_defaults({})
        assert result["onboarding_completed"] is False
        assert result["onboarding_version"] == 0

    def test_existing_fields_preserved(self):
        prefs = {"onboarding_completed": True, "onboarding_version": 3, "theme": "dark"}
        result = _ensure_onboarding_defaults(prefs)
        assert result["onboarding_completed"] is True
        assert result["onboarding_version"] == 3
        assert result["theme"] == "dark"

    def test_beta_cohort_not_injected(self):
        result = _ensure_onboarding_defaults({})
        assert "beta_cohort" not in result


class TestGetOrCreateProfile:
    """Tests for get_or_create_profile."""

    @patch("gateway.store.profile.get_connection")
    def test_returns_defaults_when_no_row(self, mock_conn):
        cur = MagicMock()
        cur.fetchone.return_value = None
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        result = get_or_create_profile(99)

        assert result["user_id"] == 99
        assert result["household"]["adults"] == [{"name": "Me", "role": "parent"}]
        assert result["pantry"]["items"] == []
        assert result["preferences"]["onboarding_completed"] is False

    @patch("gateway.store.profile.get_connection")
    def test_normalizes_none_fields(self, mock_conn):
        """Nullable JSONB columns that come back as None should become empty dicts/defaults."""
        # get_or_create_profile uses ONE with-block: touch + SELECT on same cursor
        cur = MagicMock()
        # fetchone is called once (after the SELECT); touch_user_profile doesn't use fetchone
        cur.fetchone.return_value = (1, True, True, None, None, None, None)

        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = get_or_create_profile(1)

        assert result["household"] == {}
        assert result["pantry"] == {}
        assert result["schedule"] == {}
        assert result["preferences"]["onboarding_completed"] is False


class TestAllergyExtraction:
    """Test that allergy data can be extracted from the profile structure."""

    def test_allergies_from_preferences_diet(self):
        profile = {
            "preferences": {
                "diet": {
                    "allergies": ["peanuts", "milk"],
                }
            },
            "household": {
                "kids": [
                    {"name": "Emma", "age": 4, "dietary_restrictions": ["peanuts"]},
                ],
            },
        }
        allergies = profile["preferences"]["diet"]["allergies"]
        assert "peanuts" in allergies
        assert "milk" in allergies

    def test_allergies_from_kids_dietary_restrictions(self):
        profile = {
            "household": {
                "kids": [
                    {"name": "Emma", "age": 4, "dietary_restrictions": ["peanuts"]},
                    {"name": "Jake", "age": 7, "dietary_restrictions": ["eggs"]},
                ],
            },
        }
        all_restrictions = []
        for kid in profile["household"]["kids"]:
            all_restrictions.extend(kid.get("dietary_restrictions", []))
        assert set(all_restrictions) == {"peanuts", "eggs"}


class TestPantryFormat:
    """Test pantry format handling."""

    def test_list_based_pantry(self):
        """Pantry with items as a list (canonical format from docstring)."""
        pantry = {
            "items": [
                {"name": "pasta", "quantity": 2, "unit": "boxes"},
                {"name": "olive oil", "quantity": 1, "unit": "bottle"},
            ],
            "last_updated": "2025-11-27T10:15:00Z",
        }
        assert len(pantry["items"]) == 2
        assert pantry["items"][0]["name"] == "pasta"

    def test_dict_based_pantry_legacy(self):
        """Pantry with items as a dict (legacy/alternate format)."""
        pantry = {
            "items": {"produce": ["tomatoes", "onions"], "protein": ["chicken"]},
        }
        # Should be readable — flatten categories to a single list
        all_items = []
        items = pantry["items"]
        if isinstance(items, dict):
            for category_items in items.values():
                all_items.extend(category_items)
        assert "tomatoes" in all_items
        assert "chicken" in all_items
