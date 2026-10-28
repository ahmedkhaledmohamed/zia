"""Store-layer tests for feedback functions.

Tests submit_feedback, get_user_feedback_stats, and
get_feedback_for_artifact without a live database -- psycopg is
stubbed by conftest.py.
"""
import json
from unittest.mock import patch, MagicMock

from gateway.store.feedback import (
    submit_feedback,
    get_user_feedback_stats,
    get_feedback_for_artifact,
    REASON_TAGS,
)


def _mock_conn_with_returning(returning_value):
    cur = MagicMock()
    cur.fetchone.return_value = returning_value
    cur.fetchall.return_value = []
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestSubmitFeedback:
    """Tests for submit_feedback."""

    @patch("gateway.store.feedback.upsert_memory")
    @patch("gateway.store.feedback.get_connection")
    def test_submit_returns_feedback_id(self, mock_conn_fn, mock_upsert):
        mock_conn_fn.return_value = _mock_conn_with_returning((99,))

        fb_id = submit_feedback(
            user_id=1,
            feedback_type="thumbs_up",
            target_type="artifact",
            target_id=10,
            intent="meal_planning",
        )

        assert fb_id == 99

    @patch("gateway.store.feedback.upsert_memory")
    @patch("gateway.store.feedback.get_connection")
    def test_submit_with_reason_tags(self, mock_conn_fn, mock_upsert):
        mock_conn_fn.return_value = _mock_conn_with_returning((100,))

        fb_id = submit_feedback(
            user_id=1,
            feedback_type="thumbs_down",
            target_type="artifact",
            target_id=11,
            intent="meal_planning",
            reason="Didn't match my preferences",
            reason_tags=["ignored_allergies", "not_relevant"],
        )

        assert fb_id == 100
        # Should have called upsert_memory for personalization
        mock_upsert.assert_called_once()

    def test_reason_tags_have_positive_and_negative(self):
        """Verify predefined reason tags exist for both sentiments."""
        assert len(REASON_TAGS["positive"]) > 0
        assert len(REASON_TAGS["negative"]) > 0
        assert "ignored_allergies" in REASON_TAGS["negative"]


class TestGetUserFeedbackStats:
    """Tests for get_user_feedback_stats."""

    @patch("gateway.store.feedback.get_connection")
    def test_stats_returns_structure(self, mock_conn_fn):
        cur = MagicMock()
        # First call: totals
        cur.fetchone.return_value = (15, 10, 5)
        # Subsequent fetchall calls: by_intent, negative_tags, positive_tags
        cur.fetchall.side_effect = [
            [("meal_planning", 6, 3)],                             # by_intent
            [('["ignored_allergies","not_relevant"]',)],           # negative tags
            [('["great_variety"]',)],                              # positive tags
        ]
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = get_user_feedback_stats(user_id=1)

        assert result["total_feedback"] == 15
        assert result["thumbs_up"] == 10
        assert result["thumbs_down"] == 5
        assert "by_intent" in result
        assert "common_issues" in result
        assert "common_strengths" in result


class TestGetFeedbackForArtifact:
    """Tests for get_feedback_for_artifact."""

    @patch("gateway.store.feedback.get_connection")
    def test_returns_feedback_when_exists(self, mock_conn_fn):
        from datetime import datetime
        now = datetime.utcnow()
        cur = MagicMock()
        cur.fetchone.return_value = (99, "thumbs_up", "Loved it", '["great_variety"]', now)
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = get_feedback_for_artifact(user_id=1, artifact_id=10)

        assert result is not None
        assert result["id"] == 99
        assert result["feedback_type"] == "thumbs_up"

    @patch("gateway.store.feedback.get_connection")
    def test_returns_none_when_no_feedback(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = None
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = get_feedback_for_artifact(user_id=1, artifact_id=999)

        assert result is None
