"""Tests for TrendAnalysis service (M8.5)."""

from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

import pytest

from gateway.services.trend_analysis import TrendAnalysis


@pytest.fixture
def analyzer():
    return TrendAnalysis()


def _make_week(routines=0, meals=0, chores=0, interactions=0, week_of="Mar 01"):
    return {
        "week_of": week_of,
        "routines_completed": routines,
        "meals_planned": meals,
        "chores_completed": chores,
        "ai_interactions": interactions,
    }


# ---------- empty / single week ----------

class TestEmptyWeeks:
    def test_empty_weeks_returns_empty_trends(self, analyzer):
        """Empty weeks produce empty trends and insights."""
        with patch.object(analyzer, "_week_stats", return_value=_make_week()):
            result = analyzer.analyze(user_id=1, db=MagicMock(), weeks=0)

        assert result["weeks"] == []
        assert result["trends"] == {}
        assert result["insights"] == []
        assert result["highlights"] == []

    def test_single_week_no_trends(self, analyzer):
        """Single week returns stats but no trends (need 2+)."""
        week = _make_week(routines=3, meals=2, interactions=5)
        with patch.object(analyzer, "_week_stats", return_value=week):
            result = analyzer.analyze(user_id=1, db=MagicMock(), weeks=1)

        assert len(result["weeks"]) == 1
        assert result["trends"] == {}


# ---------- trend calculation ----------

class TestTrends:
    def test_two_weeks_routines_up(self, analyzer):
        """Routines increasing >10% should report 'up'."""
        weeks = [_make_week(routines=5), _make_week(routines=10)]
        result = analyzer._calculate_trends(weeks)
        assert result["routines"] == "up"

    def test_two_weeks_routines_flat(self, analyzer):
        """Routines within 10% should report 'flat'."""
        weeks = [_make_week(routines=10), _make_week(routines=10)]
        result = analyzer._calculate_trends(weeks)
        assert result["routines"] == "flat"

    def test_two_weeks_routines_down(self, analyzer):
        """Routines decreasing >10% should report 'down'."""
        weeks = [_make_week(routines=10), _make_week(routines=5)]
        result = analyzer._calculate_trends(weeks)
        assert result["routines"] == "down"

    def test_zero_prev_nonzero_current_is_new(self, analyzer):
        """Zero previous, non-zero current should report 'new'."""
        weeks = [_make_week(routines=0), _make_week(routines=3)]
        result = analyzer._calculate_trends(weeks)
        assert result["routines"] == "new"

    def test_zero_prev_zero_current_is_flat(self, analyzer):
        """Both zero should report 'flat'."""
        weeks = [_make_week(routines=0), _make_week(routines=0)]
        result = analyzer._calculate_trends(weeks)
        assert result["routines"] == "flat"


# ---------- insights ----------

class TestInsights:
    def test_four_weeks_consistent_routines_insight(self, analyzer):
        """4 weeks with avg >= 5 routines generates consistency insight."""
        weeks = [
            _make_week(routines=5),
            _make_week(routines=6),
            _make_week(routines=7),
            _make_week(routines=5),
        ]
        insights = analyzer._generate_insights(weeks)
        assert any("Consistent routines" in i["text"] for i in insights)

    def test_four_weeks_low_routines_no_insight(self, analyzer):
        """4 weeks with avg < 5 routines should not generate consistency insight."""
        weeks = [
            _make_week(routines=1),
            _make_week(routines=2),
            _make_week(routines=1),
            _make_week(routines=2),
        ]
        insights = analyzer._generate_insights(weeks)
        assert not any("Consistent routines" in i["text"] for i in insights)

    def test_meals_increasing_insight(self, analyzer):
        """Meals increasing from first to last week generates meal insight."""
        weeks = [
            _make_week(meals=1),
            _make_week(meals=2),
            _make_week(meals=3),
            _make_week(meals=4),
        ]
        insights = analyzer._generate_insights(weeks)
        assert any("Planning more meals" in i["text"] for i in insights)


# ---------- highlights ----------

class TestHighlights:
    def test_highlights_picked_when_routines_gte_7(self, analyzer):
        """Highlights include weekly stat when routines >= 7."""
        weeks = [_make_week(routines=7)]
        highlights = analyzer._pick_highlights(weeks)
        assert any(h["label"] == "routines this week" for h in highlights)

    def test_highlights_total_when_nonzero(self, analyzer):
        """Highlights include total routines when > 0."""
        weeks = [_make_week(routines=3), _make_week(routines=2)]
        highlights = analyzer._pick_highlights(weeks)
        assert any("routines in 2 weeks" in h["label"] for h in highlights)
        total_h = next(h for h in highlights if "2 weeks" in h["label"])
        assert total_h["stat"] == "5"


# ---------- week_stats structure ----------

class TestWeekStats:
    def test_week_stats_returns_correct_structure(self, analyzer):
        """_week_stats returns dict with all expected keys."""
        mock_db = MagicMock()
        mock_db.execute.return_value.first.return_value = (0,)

        result = analyzer._week_stats(
            user_id=1,
            db=mock_db,
            start=datetime(2026, 3, 1),
            end=datetime(2026, 3, 8),
        )

        assert "week_of" in result
        assert "routines_completed" in result
        assert "meals_planned" in result
        assert "chores_completed" in result
        assert "ai_interactions" in result
        assert result["week_of"] == "Mar 01"


# ---------- chronological ordering ----------

class TestOrdering:
    def test_weeks_ordered_chronologically(self, analyzer):
        """analyze() returns weeks in chronological order (oldest first)."""
        call_order = []

        def mock_week_stats(user_id, db, start, end):
            call_order.append(start)
            return _make_week(week_of=start.strftime("%b %d"))

        with patch.object(analyzer, "_week_stats", side_effect=mock_week_stats):
            result = analyzer.analyze(user_id=1, db=MagicMock(), weeks=3)

        # The weeks list should be in chronological order
        week_labels = [w["week_of"] for w in result["weeks"]]
        assert len(week_labels) == 3
        # First week_of should be the earliest date
        assert week_labels == sorted(week_labels, key=lambda x: datetime.strptime(x, "%b %d"))
