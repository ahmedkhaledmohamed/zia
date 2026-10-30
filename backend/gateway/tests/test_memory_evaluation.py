"""Evaluation must not spend implicitly or turn provider errors into passes."""

import json
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from gateway.agents.llm_runtime import ProviderRequestError
from gateway.eval import memory_extraction as evaluation


@pytest.fixture
def run(monkeypatch, tmp_path):
    monkeypatch.delenv("TOGETHER_API_KEY", raising=False)
    monkeypatch.delenv("MODEL_MEMORY_EXTRACTION", raising=False)
    corpus = tmp_path / "corpus.json"
    corpus.write_text(json.dumps({"version": 1, "data": "synthetic", "cases": [
        {"id": "one", "user_message": "Plan dinner.", "expected_facts": []},
        {"id": "two", "user_message": "Thanks!", "expected_facts": []},
    ]}))
    monkeypatch.setattr(evaluation, "CORPUS", corpus)
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"approved_cap_usd": 5, "spent_usd": 0,
        "verified_model_prices": {"together/Qwen/Qwen3.5-9B": {
            "input_usd_per_million": .17, "output_usd_per_million": .25, "context_tokens": 262144}},
        "pricing_verified_at": datetime.now(UTC).date().isoformat()}))
    call = MagicMock(return_value={"text": '{"facts":[]}', "usage": {}})
    monkeypatch.setattr(evaluation, "structured_chat", call)
    return tmp_path / "report.json", ledger, call


def test_default_dry_run_needs_no_key_or_ledger_and_makes_no_calls(run):
    output, _, call = run
    report = evaluation.evaluate(output)
    assert report["live_calls"] == 0
    assert report["maximum_run_reservation_usd"] < 5
    call.assert_not_called()


def test_missing_key_is_rejected_before_any_spend(run):
    output, ledger, call = run
    with pytest.raises(ValueError, match="not available"):
        evaluation.evaluate(output, ledger, allow_paid=True)
    assert json.loads(ledger.read_text())["spent_usd"] == 0
    call.assert_not_called()


@pytest.mark.parametrize("approval", [0, -1, 6])
def test_invalid_budget_approval_cannot_spend(run, monkeypatch, approval):
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    data = json.loads(ledger.read_text()); data["approved_cap_usd"] = approval
    ledger.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="explicit evaluation approval"):
        evaluation.evaluate(output, ledger, allow_paid=True)
    call.assert_not_called()


def test_budget_reservation_stops_before_exceeding_cap(run, monkeypatch):
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    data = json.loads(ledger.read_text()); data["approved_cap_usd"] = .05
    ledger.write_text(json.dumps(data))
    report = evaluation.evaluate(output, ledger, allow_paid=True)
    assert report["stopped"] == "budget_cap"
    assert report["live_calls"] == 1
    assert 0 < json.loads(ledger.read_text())["spent_usd"] <= .05
    call.assert_called_once()


def test_provider_error_is_not_a_passing_empty_fact_case(run, monkeypatch):
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    call.side_effect = ProviderRequestError("private-key private household content")
    report = evaluation.evaluate(output, ledger, allow_paid=True)
    assert report["passed"] == 0
    assert report["stopped"] == "provider_error"
    assert report["live_calls"] == 1
    assert json.loads(ledger.read_text())["spent_usd"] > 0
    assert "private-key" not in output.read_text() + ledger.read_text()
    call.assert_called_once()


def test_interrupted_call_keeps_reservation_so_restart_cannot_overspend(run, monkeypatch):
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    data = json.loads(ledger.read_text()); data["approved_cap_usd"] = .05
    ledger.write_text(json.dumps(data))
    call.side_effect = KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        evaluation.evaluate(output, ledger, allow_paid=True)
    call.reset_mock()
    report = evaluation.evaluate(output, ledger, allow_paid=True)
    assert report["stopped"] == "budget_cap"
    call.assert_not_called()


def test_stale_price_confirmation_prevents_paid_call(run, monkeypatch):
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    data = json.loads(ledger.read_text()); data["pricing_verified_at"] = "2000-01-01"
    ledger.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="current Together pricing"):
        evaluation.evaluate(output, ledger, allow_paid=True)
    call.assert_not_called()


def test_a_new_models_price_must_be_verified_before_spending(run, monkeypatch):
    from gateway.model_router.task_policy import MEMORY_CANDIDATE
    output, ledger, call = run
    monkeypatch.setenv("TOGETHER_API_KEY", "synthetic")
    monkeypatch.setenv("MODEL_MEMORY_EXTRACTION", MEMORY_CANDIDATE)
    with pytest.raises(ValueError, match="current price and context limit"):
        evaluation.evaluate(output, ledger, allow_paid=True)
    call.assert_not_called()
