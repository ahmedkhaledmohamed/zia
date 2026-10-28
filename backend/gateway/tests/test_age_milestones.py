"""Tests for the AgeMilestoneService (M8.1)."""

from datetime import date, timedelta

import pytest

from gateway.services.age_milestones import AgeMilestoneService, MILESTONES


@pytest.fixture
def service():
    return AgeMilestoneService()


# ---------------------------------------------------------------------------
# check_upcoming_milestones
# ---------------------------------------------------------------------------

class TestCheckUpcomingMilestones:
    def test_kid_turning_5_in_20_days(self, service):
        """Kid with DOB that puts them 20 days from turning 5 should be flagged."""
        dob = date.today() - timedelta(days=5 * 365 - 20)
        kids = [{"name": "Emma", "date_of_birth": dob.isoformat()}]
        result = service.check_upcoming_milestones(kids, lookahead_days=30)
        assert len(result) == 1
        assert result[0]["name"] == "Emma"
        assert result[0]["milestone_age"] == 5
        assert result[0]["milestone_label"] == "School-age transition"
        assert result[0]["days_until"] <= 30

    def test_no_upcoming_milestones(self, service):
        """Kid far from any milestone should return empty."""
        # 3-year-old — next milestone is 5, ~2 years away
        kids = [{"name": "Jake", "age_years": 3}]
        result = service.check_upcoming_milestones(kids, lookahead_days=30)
        assert result == []

    def test_empty_kids_list(self, service):
        result = service.check_upcoming_milestones([], lookahead_days=30)
        assert result == []

    def test_kid_with_no_age_or_dob(self, service):
        """Kid missing both age_years and date_of_birth is skipped gracefully."""
        kids = [{"name": "Mystery"}]
        result = service.check_upcoming_milestones(kids, lookahead_days=30)
        assert result == []

    def test_kid_past_all_milestones(self, service):
        """A 14-year-old has no upcoming milestones."""
        kids = [{"name": "Teen", "age_years": 14}]
        result = service.check_upcoming_milestones(kids, lookahead_days=365)
        assert result == []


# ---------------------------------------------------------------------------
# get_age_context_for_agent
# ---------------------------------------------------------------------------

class TestGetAgeContextForAgent:
    def test_routines_4_year_old(self, service):
        """A 4-year-old should get preschool-level routine context."""
        kids = [{"name": "Liam", "age_years": 4}]
        ctx = service.get_age_context_for_agent(kids, "routines")
        assert "Liam" in ctx
        assert "Preschool readiness" in ctx
        assert "3-4 step routines" in ctx

    def test_chores_7_year_old(self, service):
        """A 7-year-old should get chore tips like dishwasher, vacuum."""
        kids = [{"name": "Mia", "age_years": 7}]
        ctx = service.get_age_context_for_agent(kids, "chores")
        assert "dishwasher" in ctx.lower()
        assert "vacuum" in ctx.lower()

    def test_meals_10_year_old(self, service):
        """A 10-year-old should mention independent cooking."""
        kids = [{"name": "Noah", "age_years": 10}]
        ctx = service.get_age_context_for_agent(kids, "meals")
        assert "recipes independently" in ctx.lower()

    def test_meal_planning_alias(self, service):
        """agent_type 'meal_planning' should map to 'meals' domain."""
        kids = [{"name": "Ava", "age_years": 5}]
        ctx = service.get_age_context_for_agent(kids, "meal_planning")
        assert "measure ingredients" in ctx.lower()

    def test_empty_kids_returns_empty(self, service):
        ctx = service.get_age_context_for_agent([], "routines")
        assert ctx == ""

    def test_kid_with_no_age_graceful(self, service):
        """Kid without age_years is skipped, doesn't crash."""
        kids = [{"name": "Unknown"}]
        ctx = service.get_age_context_for_agent(kids, "routines")
        assert ctx == ""

    def test_multiple_kids_different_ages(self, service):
        """Multiple kids produce context lines for each."""
        kids = [
            {"name": "Emma", "age_years": 4},
            {"name": "Jake", "age_years": 10},
        ]
        ctx = service.get_age_context_for_agent(kids, "routines")
        assert "Emma" in ctx
        assert "Jake" in ctx
        assert "Preschool readiness" in ctx
        assert "Pre-teen capability" in ctx

    def test_different_agent_types_give_different_context(self, service):
        """Routines vs chores vs meals should produce different tips for the same kid."""
        kids = [{"name": "Zoe", "age_years": 7}]
        ctx_routines = service.get_age_context_for_agent(kids, "routines")
        ctx_chores = service.get_age_context_for_agent(kids, "chores")
        ctx_meals = service.get_age_context_for_agent(kids, "meals")

        # Each should contain domain-specific content
        assert "homework" in ctx_routines.lower() or "checklist" in ctx_routines.lower()
        assert "dishwasher" in ctx_chores.lower()
        assert "sandwiches" in ctx_meals.lower() or "salad" in ctx_meals.lower()

        # They should not all be identical
        assert not (ctx_routines == ctx_chores == ctx_meals)

    def test_kid_exactly_at_milestone_age(self, service):
        """A kid exactly at a milestone age should get that milestone's context."""
        kids = [{"name": "Ella", "age_years": 5}]
        ctx = service.get_age_context_for_agent(kids, "chores")
        assert "School-age transition" in ctx
        assert "Make bed" in ctx or "sort laundry" in ctx.lower()
