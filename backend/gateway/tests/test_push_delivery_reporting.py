"""Real push orchestration with synthetic persistence/provider boundaries; no messages are sent."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from gateway.jobs import push_suggestions as job
from gateway.services import push_notifications as push


def test_daily_dinner_prompt_does_not_infer_an_assignment_from_library_artifacts(monkeypatch):
    monkeypatch.setattr(push, "get_or_create_profile", lambda _: {"preferences": {
        "timezone": "America/Toronto", "notifications": {
            "enabled": True, "dinner_reminder": True, "morning_briefing": False,
            "bedtime_reminder": False, "weekly_planning": False,
        },
    }})
    monkeypatch.setattr(push, "get_time_context", lambda **_: {})
    monkeypatch.setattr(push, "_next_occurrence", lambda *_: "2026-10-29T16:30:00-04:00")
    artifact_query = MagicMock(side_effect=AssertionError("Library existence cannot establish tonight"))
    monkeypatch.setattr("gateway.store.artifacts.list_artifacts", artifact_query)
    dinner, = push.generate_scheduled_notifications(MagicMock(), 1)
    assert dinner["title"] == "Review Dinner"
    assert dinner["body"] == "Open Today to check or plan dinner."
    assert dinner["deep_link"] == "zia://home"
    assert dinner["data"] == {"type": "dinner_reminder"}
    artifact_query.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("platform", ["ios", "android", "unsupported"])
async def test_unconfigured_transport_never_reports_delivery_or_logs_content(platform, caplog):
    assert not await push.send_push_notification("synthetic-private-token", platform, {
        "title": "Synthetic private dinner", "body": "Synthetic household content",
    })
    assert "synthetic-private-token" not in caplog.text
    assert "Synthetic private dinner" not in caplog.text
    assert "Synthetic household content" not in caplog.text


@pytest.fixture
def suggestion_job(monkeypatch):
    monkeypatch.setattr(job, "SessionLocal", MagicMock())
    monkeypatch.setattr(job, "get_pushable_user_ids", lambda _: [1])
    monkeypatch.setattr(job, "generate_suggestions", lambda **_: [{
        "id": "synthetic-suggestion", "type": "meal_planning", "title": "Plan dinners",
        "description": "Review dates", "relevance_score": 0.9,
    }])
    monkeypatch.setattr(job, "get_user_device_tokens", lambda *_: [
        {"token": "synthetic-ios", "platform": "ios"},
        {"token": "synthetic-android", "platform": "android"},
    ])
    capture = MagicMock()
    monkeypatch.setattr(job.analytics, "capture", capture)
    return capture


@pytest.mark.asyncio
async def test_job_with_real_unconfigured_senders_records_no_sent_events(suggestion_job):
    stats = await job.run_push_suggestions()
    assert stats["users_checked"] == 1
    assert stats["suggestions_generated"] == 1
    assert stats["pushes_sent"] == 0
    assert stats["pushes_previewed"] == 0
    suggestion_job.assert_not_called()


@pytest.mark.asyncio
async def test_dry_run_counts_preview_separately_without_calling_transport(monkeypatch, suggestion_job):
    sender = AsyncMock()
    monkeypatch.setattr(job, "send_push_notification", sender)
    stats = await job.run_push_suggestions(dry_run=True)
    assert stats["pushes_previewed"] == 1
    assert stats["pushes_sent"] == 0
    sender.assert_not_called()
    suggestion_job.assert_not_called()


@pytest.mark.asyncio
async def test_partial_device_success_counts_only_acknowledged_sends(monkeypatch, suggestion_job):
    sender = AsyncMock(side_effect=[False, True])
    monkeypatch.setattr(job, "send_push_notification", sender)
    stats = await job.run_push_suggestions()
    assert stats["pushes_sent"] == 1
    assert stats["pushes_previewed"] == 0
    suggestion_job.assert_called_once()
    assert suggestion_job.call_args.args[2]["devices_sent"] == 1


@pytest.mark.asyncio
async def test_control_strategy_does_not_send_or_preview(monkeypatch, suggestion_job):
    sender = AsyncMock()
    monkeypatch.setattr(job, "send_push_notification", sender)
    stats = await job.run_push_suggestions(strategy="control", dry_run=True)
    assert stats["pushes_sent"] == stats["pushes_previewed"] == 0
    sender.assert_not_called()
    suggestion_job.assert_not_called()
