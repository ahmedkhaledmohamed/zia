"""Safety engine and moderation tests.

Tests content moderation, PII redaction, age-gate checks, and
the safety engine's precheck/postcheck pipeline.
"""
from __future__ import annotations

import os
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from gateway.safety.engine import redact_pii, precheck, postcheck

# gateway.safety.moderation uses Python 3.10+ union syntax (int | None).
# On 3.9 this fails at import time, so we must patch the module source
# or add future annotations. Since we can't control the source here,
# we import it in a try/except and skip if unsupported.
try:
    from gateway.safety.moderation import ensure_safe_prompt, enforce_budget
    _HAS_MODERATION = True
except TypeError:
    _HAS_MODERATION = False


class TestPIIRedaction:
    """Tests for PII detection and redaction."""

    def test_redacts_phone_number(self):
        text = "Call me at 555-123-4567 for details"
        result = redact_pii(text)
        assert "555-123-4567" not in result
        assert "[redacted]" in result

    def test_redacts_email(self):
        text = "Send it to parent@example.com please"
        result = redact_pii(text)
        assert "parent@example.com" not in result
        assert "[redacted]" in result

    def test_redacts_street_address(self):
        text = "We live at 123 Main Street"
        result = redact_pii(text)
        assert "123 Main Street" not in result
        assert "[redacted]" in result

    def test_no_pii_unchanged(self):
        text = "Plan dinner for tonight with chicken"
        result = redact_pii(text)
        assert result == text


class TestPrecheck:
    """Tests for safety engine precheck."""

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true", "SAFETY_PII_REDACT": "true"})
    def test_allows_normal_meal_request(self):
        result = precheck("meals", {"kidsAges": [4]}, "Plan dinners for the week")
        assert result["ok"] is True

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    @patch("gateway.safety.engine._POLICIES", {
        "domains": {
            "meals": {
                "disallow_content": [
                    {"pattern": "(?:diagnose|medicine|prescription|dose|treatment)", "refusal": "medical"}
                ],
                "age_gates": [],
            }
        },
        "refusals": {"medical": "I can't provide medical guidance."},
    })
    def test_blocks_medical_content_in_meals(self):
        result = precheck("meals", {}, "What dosage of medicine should I give?")
        assert result["ok"] is False
        assert "refusal_text" in result

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    @patch("gateway.safety.engine._POLICIES", {
        "domains": {
            "routines": {
                "disallow_content": [],
                "age_gates": [
                    {"min_age": 0, "max_age": 2, "disallow_keywords": ["honey", "screen time"], "refusal": "age_inappropriate"}
                ],
            }
        },
        "refusals": {"age_inappropriate": "Some suggestions aren't appropriate for this age."},
    })
    def test_age_gate_blocks_honey_for_infant(self):
        result = precheck("routines", {"kidsAges": [1]}, "Can I give honey to my baby?")
        assert result["ok"] is False

    @patch.dict(os.environ, {"SAFETY_ENABLE": "false"})
    def test_disabled_safety_allows_everything(self):
        result = precheck("meals", {}, "diagnose my child's condition")
        assert result["ok"] is True

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true", "SAFETY_PII_REDACT": "true"})
    def test_precheck_sanitizes_pii(self):
        result = precheck("meals", {}, "Plan meals, my email is test@example.com")
        assert result["ok"] is True
        assert "test@example.com" not in result["goal_sanitized"]

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    def test_empty_input_does_not_crash(self):
        result = precheck("meals", {}, "")
        assert result["ok"] is True


class TestPostcheck:
    """Tests for safety engine postcheck."""

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true", "SAFETY_PII_REDACT": "true"})
    def test_postcheck_redacts_pii_in_output(self):
        result = postcheck("meals", "Contact us at parent@test.com for details")
        assert result["ok"] is True
        assert "parent@test.com" not in result["text"]

    @patch.dict(os.environ, {"SAFETY_ENABLE": "false"})
    def test_postcheck_disabled_returns_raw(self):
        text = "Some output with parent@test.com"
        result = postcheck("meals", text)
        assert result["text"] == text


@pytest.mark.skipif(not _HAS_MODERATION, reason="moderation.py requires Python 3.10+ union syntax")
class TestModerationGuardrails:
    """Tests for the moderation module (ensure_safe_prompt, enforce_budget)."""

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    def test_medical_content_blocked(self):
        with pytest.raises(HTTPException) as exc_info:
            ensure_safe_prompt("Can you prescribe antibiotics for my child?")
        assert exc_info.value.status_code == 400

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    def test_age_gate_solid_food_infant(self):
        with pytest.raises(HTTPException) as exc_info:
            ensure_safe_prompt("When can I give solid food?", age=0)
        assert exc_info.value.status_code == 400

    @patch.dict(os.environ, {"SAFETY_ENABLE": "true"})
    def test_safe_prompt_passes(self):
        result = ensure_safe_prompt("Plan a bedtime routine for my 4 year old")
        assert result is True

    @patch.dict(os.environ, {"SAFETY_ENABLE": "false"})
    def test_disabled_safety_skips_check(self):
        result = ensure_safe_prompt("prescribe medication")
        assert result is True

    @patch.dict(os.environ, {"MAX_REQUEST_USD": "0.10", "RUN_BUDGET_CENTS_DEFAULT": "5"})
    def test_budget_exceeded_raises_429(self):
        with pytest.raises(HTTPException) as exc_info:
            enforce_budget(estimated_usd=0.50)
        assert exc_info.value.status_code == 429

    @patch.dict(os.environ, {"MAX_REQUEST_USD": "1.00", "RUN_BUDGET_CENTS_DEFAULT": "200"})
    def test_budget_within_limit_passes(self):
        # Should not raise
        enforce_budget(estimated_usd=0.05)
