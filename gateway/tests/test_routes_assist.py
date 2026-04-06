"""Tests for POST /v1/assist/stream — the core AI streaming endpoint.

Validates auth gating, request validation, safety precheck, quota enforcement,
mode routing, and conversation context handling. The orchestrator is mocked
so no LLM calls are made.
"""
import json
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.assist import router as assist_router
from gateway.auth.dependencies import get_current_user
from gateway.routes.assist import get_db
from gateway.rate_limit import rate_limiter


# ---------------------------------------------------------------------------
# Minimal FastAPI app for testing (same pattern as other route tests)
# ---------------------------------------------------------------------------

app = FastAPI()
app.include_router(assist_router, prefix="/v1")

# Override DB dependency globally
_mock_db = MagicMock()

def _override_db():
    return _mock_db

async def _noop_rate_limiter():
    return None

app.dependency_overrides[get_db] = _override_db
app.dependency_overrides[rate_limiter] = _noop_rate_limiter


def _override_user():
    """Authenticated user stub returning user_id=1."""
    return 1

def _apply_auth():
    """Helper: set the auth override so requests are authenticated."""
    app.dependency_overrides[get_current_user] = _override_user

def _clear_auth():
    """Helper: remove the auth override so requests are unauthenticated."""
    app.dependency_overrides.pop(get_current_user, None)


client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _valid_body(**overrides):
    """Return a minimal valid request body, with optional overrides."""
    body = {"goal": "Plan 3 easy dinners for my family"}
    body.update(overrides)
    return body


def _collect_sse_events(response) -> list[dict]:
    """Parse concatenated JSON objects from an SSE response.

    The streaming endpoint yields JSON objects back-to-back without
    newline separators, so we use a simple brace-depth scanner.
    """
    events = []
    text = response.text.strip()
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    events.append(json.loads(text[start : i + 1]))
                except json.JSONDecodeError:
                    pass
                start = None
    return events


# ---------------------------------------------------------------------------
# Patches applied to every test that hits the full endpoint flow.
# We mock the expensive/external bits: orchestrator, context builder,
# conversations, safety, quota, analytics, knowledge graph, etc.
# ---------------------------------------------------------------------------

_COMMON_PATCHES = {
    "build_context": patch(
        "gateway.routes.assist.build_context",
        return_value={"profile": {}, "language": "en"},
    ),
    "precheck": patch(
        "gateway.routes.assist.precheck",
        return_value={"ok": True, "goal_sanitized": "Plan 3 easy dinners"},
    ),
    "ensure_safe_prompt": patch("gateway.routes.assist.ensure_safe_prompt"),
    "enforce_budget": patch("gateway.routes.assist.enforce_budget"),
    "check_user_quota": patch(
        "gateway.routes.assist.check_user_quota",
        return_value={"allowed": True, "quota": 1000, "used": 5, "remaining": 995, "reset_date": "2026-05-01"},
    ),
    "get_user_tier": patch(
        "gateway.routes.assist.get_user_tier",
        return_value="free",
    ),
    "get_or_create_active_conversation": patch(
        "gateway.routes.assist.get_or_create_active_conversation",
        return_value={"id": 100},
    ),
    "get_conversation": patch(
        "gateway.routes.assist.get_conversation",
        return_value=None,
    ),
    "get_context_messages": patch(
        "gateway.routes.assist.get_context_messages",
        return_value=[],
    ),
    "add_message": patch("gateway.routes.assist.add_message"),
    "analytics_capture": patch("gateway.routes.assist.analytics.capture"),
    "kg_extract": patch("gateway.routes.assist.kg_extract_and_store"),
    "load_experiments": patch(
        "gateway.routes.assist.EXPERIMENTS",
        {},
    ),
    "enqueue_eval": patch("gateway.routes.assist.enqueue_eval"),
    "get_or_create_profile": patch(
        "gateway.routes.assist.get_or_create_profile",
        return_value={},
    ),
}


def _make_streaming_orchestrator(**kwargs):
    """Create a mock ParentingOrchestrator whose run_streaming yields tokens + final result."""
    final_text = kwargs.get("text", "Here is your meal plan.")
    intent = kwargs.get("intent", "meals")

    async def _run_streaming(user_id, prompt, context):
        yield ("Here is your meal plan.", None)
        yield (None, {
            "text": final_text,
            "meta": {"intent": intent},
            "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
        })

    mock_orch_cls = MagicMock()
    mock_orch_instance = MagicMock()
    mock_orch_instance.run_streaming = _run_streaming
    mock_orch_cls.return_value = mock_orch_instance
    return mock_orch_cls


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestAssistStreamAuth:
    """1. Auth gating — no token means error."""

    def test_no_auth_returns_401(self):
        _clear_auth()
        resp = client.post("/v1/assist/stream", json=_valid_body())
        assert resp.status_code == 401

    def test_with_auth_returns_200(self):
        _apply_auth()
        with (
            _COMMON_PATCHES["build_context"],
            _COMMON_PATCHES["precheck"],
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            _COMMON_PATCHES["check_user_quota"],
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["add_message"],
            _COMMON_PATCHES["analytics_capture"],
            _COMMON_PATCHES["kg_extract"],
            _COMMON_PATCHES["enqueue_eval"],
            _COMMON_PATCHES["get_or_create_profile"],
            patch("gateway.routes.assist.ParentingOrchestrator", _make_streaming_orchestrator()),
            patch("gateway.routes.assist.postcheck", return_value={"text": "Here is your meal plan."}),
            patch("gateway.routes.assist.SessionLocal"),
        ):
            resp = client.post("/v1/assist/stream", json=_valid_body())
            assert resp.status_code == 200
            assert "text/event-stream" in resp.headers["content-type"]


class TestAssistStreamValidation:
    """3 & 7. Request body validation."""

    def setup_method(self):
        _apply_auth()

    def test_missing_goal_returns_422(self):
        resp = client.post("/v1/assist/stream", json={})
        assert resp.status_code == 422

    def test_goal_present_accepted(self):
        with (
            _COMMON_PATCHES["build_context"],
            _COMMON_PATCHES["precheck"],
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            _COMMON_PATCHES["check_user_quota"],
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["add_message"],
            _COMMON_PATCHES["analytics_capture"],
            _COMMON_PATCHES["kg_extract"],
            _COMMON_PATCHES["enqueue_eval"],
            _COMMON_PATCHES["get_or_create_profile"],
            patch("gateway.routes.assist.ParentingOrchestrator", _make_streaming_orchestrator()),
            patch("gateway.routes.assist.postcheck", return_value={"text": "Plan text."}),
            patch("gateway.routes.assist.SessionLocal"),
        ):
            resp = client.post("/v1/assist/stream", json=_valid_body())
            assert resp.status_code == 200


class TestAssistStreamModeRouting:
    """4. Mode parameter routes to correct agent type."""

    def setup_method(self):
        _apply_auth()

    @pytest.mark.parametrize("mode,expected_domain", [
        ("meals", ["meals"]),
        ("routines", ["routines"]),
        ("chores", ["chores"]),
    ])
    def test_mode_sets_domain_context(self, mode, expected_domain):
        mock_build = MagicMock(return_value={"profile": {}, "language": "en"})
        with (
            patch("gateway.routes.assist.build_context", mock_build),
            _COMMON_PATCHES["precheck"],
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            _COMMON_PATCHES["check_user_quota"],
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["add_message"],
            _COMMON_PATCHES["analytics_capture"],
            _COMMON_PATCHES["kg_extract"],
            _COMMON_PATCHES["enqueue_eval"],
            _COMMON_PATCHES["get_or_create_profile"],
            patch("gateway.routes.assist.ParentingOrchestrator", _make_streaming_orchestrator(intent=mode)),
            patch("gateway.routes.assist.postcheck", return_value={"text": "Plan text."}),
            patch("gateway.routes.assist.SessionLocal"),
        ):
            resp = client.post("/v1/assist/stream", json=_valid_body(mode=mode))
            assert resp.status_code == 200
            # Verify build_context was called with the correct domains
            call_kwargs = mock_build.call_args
            assert call_kwargs.kwargs.get("domains") == expected_domain or call_kwargs[1].get("domains") == expected_domain


class TestAssistStreamSafety:
    """5. Safety precheck is called before orchestration."""

    def setup_method(self):
        _apply_auth()

    def test_precheck_refusal_returns_refusal_event(self):
        """When precheck says not ok, endpoint returns a refusal SSE event."""
        mock_precheck = MagicMock(return_value={
            "ok": False,
            "refusal_text": "I cannot help with that.",
        })
        with (
            _COMMON_PATCHES["build_context"],
            patch("gateway.routes.assist.precheck", mock_precheck),
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["analytics_capture"],
        ):
            resp = client.post("/v1/assist/stream", json=_valid_body())
            assert resp.status_code == 200
            events = _collect_sse_events(resp)
            event_types = [e.get("event") for e in events]
            assert "refusal" in event_types

    def test_precheck_called_with_goal(self):
        """Precheck receives the goal text for content analysis."""
        mock_precheck = MagicMock(return_value={
            "ok": True,
            "goal_sanitized": "my goal",
        })
        with (
            _COMMON_PATCHES["build_context"],
            patch("gateway.routes.assist.precheck", mock_precheck),
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            _COMMON_PATCHES["check_user_quota"],
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["add_message"],
            _COMMON_PATCHES["analytics_capture"],
            _COMMON_PATCHES["kg_extract"],
            _COMMON_PATCHES["enqueue_eval"],
            _COMMON_PATCHES["get_or_create_profile"],
            patch("gateway.routes.assist.ParentingOrchestrator", _make_streaming_orchestrator()),
            patch("gateway.routes.assist.postcheck", return_value={"text": "Plan."}),
            patch("gateway.routes.assist.SessionLocal"),
        ):
            client.post("/v1/assist/stream", json=_valid_body(goal="my goal"))
            mock_precheck.assert_called_once()
            # Third positional arg is the goal text
            assert mock_precheck.call_args[0][2] == "my goal"


class TestAssistStreamQuota:
    """6. Quota check blocks when user exceeds limit."""

    def setup_method(self):
        _apply_auth()

    def test_quota_exceeded_returns_quota_event(self):
        mock_quota = MagicMock(return_value={
            "allowed": False,
            "quota": 10,
            "used": 10,
            "remaining": 0,
            "reset_date": "2026-05-01",
        })
        with (
            _COMMON_PATCHES["build_context"],
            _COMMON_PATCHES["precheck"],
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            patch("gateway.routes.assist.check_user_quota", mock_quota),
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            _COMMON_PATCHES["get_conversation"],
            _COMMON_PATCHES["get_context_messages"],
            _COMMON_PATCHES["analytics_capture"],
        ):
            resp = client.post("/v1/assist/stream", json=_valid_body())
            assert resp.status_code == 200
            events = _collect_sse_events(resp)
            event_types = [e.get("event") for e in events]
            assert "quota_exceeded" in event_types
            # Verify quota data is included
            quota_event = next(e for e in events if e.get("event") == "quota_exceeded")
            assert quota_event["data"]["used"] == 10
            assert quota_event["data"]["quota"] == 10


class TestAssistStreamConversation:
    """8. Conversation context passed when conversation_id provided."""

    def setup_method(self):
        _apply_auth()

    def test_conversation_id_uses_existing_conversation(self):
        mock_get_conv = MagicMock(return_value={"id": 42})
        mock_get_msgs = MagicMock(return_value=[
            {"role": "user", "content": "Previous message"},
        ])
        mock_build = MagicMock(return_value={"profile": {}, "language": "en"})

        with (
            patch("gateway.routes.assist.build_context", mock_build),
            _COMMON_PATCHES["precheck"],
            _COMMON_PATCHES["ensure_safe_prompt"],
            _COMMON_PATCHES["enforce_budget"],
            _COMMON_PATCHES["check_user_quota"],
            _COMMON_PATCHES["get_user_tier"],
            _COMMON_PATCHES["get_or_create_active_conversation"],
            patch("gateway.routes.assist.get_conversation", mock_get_conv),
            patch("gateway.routes.assist.get_context_messages", mock_get_msgs),
            _COMMON_PATCHES["add_message"],
            _COMMON_PATCHES["analytics_capture"],
            _COMMON_PATCHES["kg_extract"],
            _COMMON_PATCHES["enqueue_eval"],
            _COMMON_PATCHES["get_or_create_profile"],
            patch("gateway.routes.assist.ParentingOrchestrator", _make_streaming_orchestrator()),
            patch("gateway.routes.assist.postcheck", return_value={"text": "Plan."}),
            patch("gateway.routes.assist.SessionLocal"),
        ):
            resp = client.post(
                "/v1/assist/stream",
                json=_valid_body(conversation_id=42),
            )
            assert resp.status_code == 200
            # Verify get_conversation was called with the provided ID
            mock_get_conv.assert_called_once_with(42, 1)
            # Verify conversation history was fetched
            mock_get_msgs.assert_called_once_with(42, 1)
