"""Route-level tests for /v1/vision endpoints (M8.3).

Uses a minimal FastAPI app with the vision router to avoid loading
the full app. Dependencies are stubbed via conftest.py.
"""
from io import BytesIO
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.vision import router
from gateway.auth.dependencies import get_current_user
from gateway.deps import get_db

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True, db=None):
    """Build a lightweight test client with the vision router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


def _small_image() -> bytes:
    """Return a tiny valid-ish JPEG payload (not a real JPEG, but enough for the endpoint)."""
    return b"\xff\xd8\xff\xe0" + b"\x00" * 100


class TestAnalyzeImage:
    """Tests for POST /v1/vision/analyze."""

    def test_valid_image_returns_response(self):
        db = MagicMock()
        client = _make_client(db=db)

        resp = client.post(
            "/v1/vision/analyze",
            data={"analysis_type": "recipe", "context": ""},
            files={"image": ("photo.jpg", BytesIO(_small_image()), "image/jpeg")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["analysis_type"] == "recipe"
        assert body["status"] == "vision_model_required"
        assert body["image_size_bytes"] > 0

    def test_missing_image_returns_422(self):
        db = MagicMock()
        client = _make_client(db=db)

        resp = client.post(
            "/v1/vision/analyze",
            data={"analysis_type": "recipe"},
        )
        assert resp.status_code == 422

    def test_invalid_analysis_type_returns_400(self):
        db = MagicMock()
        client = _make_client(db=db)

        resp = client.post(
            "/v1/vision/analyze",
            data={"analysis_type": "invalid_type"},
            files={"image": ("photo.jpg", BytesIO(_small_image()), "image/jpeg")},
        )
        assert resp.status_code == 400
        assert "Invalid analysis_type" in resp.json()["detail"]

    def test_image_too_large_returns_413(self):
        db = MagicMock()
        client = _make_client(db=db)

        big_image = b"\x00" * (6 * 1024 * 1024)  # 6 MB
        resp = client.post(
            "/v1/vision/analyze",
            data={"analysis_type": "pantry"},
            files={"image": ("big.jpg", BytesIO(big_image), "image/jpeg")},
        )
        assert resp.status_code == 413
        assert "too large" in resp.json()["detail"].lower()
