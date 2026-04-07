"""Tests for the SubstitutionService (M8.4).

Validates offline ingredient lookup, allergen filtering, pantry matching,
and budget alternatives.
"""
from gateway.services.substitutions import SubstitutionService


def _service() -> SubstitutionService:
    return SubstitutionService()


class TestFindSubstitutions:
    """Core substitution lookup tests."""

    def test_chicken_breast_returns_alternatives(self):
        svc = _service()
        results = svc.find_substitutions("chicken breast")
        names = [r["name"] for r in results]
        assert len(results) >= 2
        assert "tofu" in names
        assert all(r["category"] == "proteins" for r in results)

    def test_unknown_ingredient_returns_empty(self):
        svc = _service()
        results = svc.find_substitutions("unicorn meat")
        assert results == []

    def test_normalize_handles_mixed_case(self):
        svc = _service()
        results = svc.find_substitutions("Chicken Breast")
        assert len(results) >= 2


class TestAllergenFiltering:
    """Substitutions must exclude items matching user allergies."""

    def test_filters_allergens(self):
        svc = _service()
        # "coconut" subs should be excluded when coconut is an allergen
        results = svc.find_substitutions("milk", allergies=["coconut"])
        names = [r["name"] for r in results]
        assert all("coconut" not in n.lower() for n in names)

    def test_no_allergies_returns_all(self):
        svc = _service()
        results_with = svc.find_substitutions("milk", allergies=[])
        results_without = svc.find_substitutions("milk")
        assert len(results_with) == len(results_without)


class TestPantryMatches:
    """Pantry-aware flagging of available substitutes."""

    def test_marks_pantry_items(self):
        svc = _service()
        pantry = {"items": {"protein": ["tofu", "chicken thigh"]}}
        results = svc.find_substitutions("chicken breast", pantry=pantry)
        tofu_entry = next(r for r in results if r["name"] == "tofu")
        assert tofu_entry["in_pantry"] is True

    def test_empty_pantry_no_matches(self):
        svc = _service()
        pantry = {"items": {}}
        results = svc.find_substitutions("chicken breast", pantry=pantry)
        assert all(r["in_pantry"] is False for r in results)


class TestBudgetAlternatives:
    """Budget-friendly alternative lookups."""

    def test_budget_alternative_found(self):
        svc = _service()
        alt = svc.find_budget_alternative("salmon")
        assert alt is not None
        assert alt["name"] == "canned tuna"
        assert "60%" in alt["savings"]

    def test_budget_alternative_not_found(self):
        svc = _service()
        alt = svc.find_budget_alternative("tofu")
        assert alt is None
