"""Exercise cron dispatch and authorization without Redis, DB writes or model calls."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# The shared test configuration stubs database models. Keep the evaluation
# model isolated too; the endpoint itself and its auth checks are real.
with patch.dict(sys.modules, {"gateway.eval.models": SimpleNamespace(EvalResult=MagicMock())}):
    from gateway.routes import internal


@pytest.fixture
def cron(monkeypatch):
    monkeypatch.setenv("CRON_SECRET", "test-cron-secret")
    dequeue = MagicMock(return_value=None)
    judge = MagicMock(return_value=({"helpfulness": 1.0}, "{}"))
    session = MagicMock()
    monkeypatch.setattr(internal, "dequeue_eval", dequeue)
    monkeypatch.setattr(internal, "llm_judge", judge)
    monkeypatch.setattr(internal, "SessionLocal", session)
    app = FastAPI()
    app.include_router(internal.router, prefix="/v1")
    return TestClient(app), dequeue, judge, session


def test_configured_vercel_get_processes_queue(cron):
    client, dequeue, judge, session = cron
    config = json.loads((Path(__file__).parents[2] / "vercel.json").read_text())
    path = config["crons"][0]["path"]
    dequeue.side_effect = [{"user_id": 1, "prompt": "Dinner", "answer": "Plan"}, None]

    response = client.get(path, headers={"Authorization": "Bearer test-cron-secret"})

    assert response.status_code == 200
    assert response.json() == {"processed": 1, "errors": 0}
    judge.assert_called_once()
    session.return_value.__enter__.return_value.commit.assert_called_once()


@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("authorization", [None, "Bearer wrong", ""])
def test_unauthorized_calls_never_touch_queue_or_models(cron, method, authorization):
    client, dequeue, judge, session = cron
    headers = {} if authorization is None else {"Authorization": authorization}
    response = getattr(client, method)("/v1/internal/process-evals", headers=headers)
    assert response.status_code == 401
    dequeue.assert_not_called()
    judge.assert_not_called()
    session.assert_not_called()


@pytest.mark.parametrize("configured_secret", [None, ""])
def test_missing_server_secret_fails_closed(cron, monkeypatch, configured_secret):
    client, dequeue, judge, session = cron
    if configured_secret is None:
        monkeypatch.delenv("CRON_SECRET")
    else:
        monkeypatch.setenv("CRON_SECRET", configured_secret)
    response = client.get("/v1/internal/process-evals")
    assert response.status_code == 401
    dequeue.assert_not_called()
    judge.assert_not_called()
    session.assert_not_called()


def test_authorized_post_remains_supported(cron):
    client, dequeue, _, _ = cron
    response = client.post(
        "/v1/internal/process-evals", headers={"Authorization": "Bearer test-cron-secret"}
    )
    assert response.json() == {"processed": 0, "errors": 0}
    dequeue.assert_called_once_with(block=False)
