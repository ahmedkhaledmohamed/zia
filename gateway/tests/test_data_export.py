"""Tests for data export endpoint (M7.5)."""
import pytest
import zipfile
import io
import json
from unittest.mock import patch, MagicMock


class TestDataExport:
    """Test the /v1/account/export endpoint."""

    def test_export_returns_zip(self):
        """Export should return a valid ZIP file."""
        from fastapi.testclient import TestClient
        from gateway.main import app

        client = TestClient(app)

        with patch("gateway.auth.dependencies.get_current_user", return_value=1), \
             patch("gateway.routes.data_export.get_db") as mock_db:
            mock_session = MagicMock()
            # Mock rate limit check (no previous export)
            mock_session.execute.return_value.fetchone.return_value = None
            mock_session.execute.return_value.fetchall.return_value = []
            mock_db.return_value = mock_session

            response = client.get(
                "/v1/account/export",
                headers={"Authorization": "Bearer test-token"},
            )

            assert response.status_code == 200
            assert response.headers["content-type"] == "application/zip"

            # Verify it's a valid ZIP
            zip_data = io.BytesIO(response.content)
            with zipfile.ZipFile(zip_data, "r") as zf:
                names = zf.namelist()
                assert "profile.json" in names
                assert "artifacts.json" in names
                assert "conversations.json" in names
                assert "memories.json" in names
                assert "usage_summary.json" in names
                assert "README.txt" in names

                # Verify JSON files are valid
                for name in names:
                    if name.endswith(".json"):
                        content = zf.read(name)
                        data = json.loads(content)
                        assert isinstance(data, (dict, list))

    def test_export_readme_contains_user_id(self):
        """README should contain the user ID."""
        from fastapi.testclient import TestClient
        from gateway.main import app

        client = TestClient(app)

        with patch("gateway.auth.dependencies.get_current_user", return_value=42), \
             patch("gateway.routes.data_export.get_db") as mock_db:
            mock_session = MagicMock()
            mock_session.execute.return_value.fetchone.return_value = None
            mock_session.execute.return_value.fetchall.return_value = []
            mock_db.return_value = mock_session

            response = client.get(
                "/v1/account/export",
                headers={"Authorization": "Bearer test-token"},
            )

            zip_data = io.BytesIO(response.content)
            with zipfile.ZipFile(zip_data, "r") as zf:
                readme = zf.read("README.txt").decode("utf-8")
                assert "User ID: 42" in readme

    def test_export_requires_auth(self):
        """Export endpoint should require authentication."""
        from fastapi.testclient import TestClient
        from gateway.main import app

        client = TestClient(app)
        response = client.get("/v1/account/export")
        assert response.status_code in (401, 403, 422)
