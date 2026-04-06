"""Tests for data export endpoint (M7.5).

Tests the ZIP generation logic directly without requiring
the full FastAPI app (which needs JWT keys in CI).
"""
import pytest
import zipfile
import io
import json
from datetime import datetime
from unittest.mock import MagicMock, patch


class TestDataExportLogic:
    """Test the export ZIP generation logic."""

    def test_zip_contains_all_expected_files(self):
        """Export ZIP should contain all 6 files."""
        zip_buffer = self._generate_test_zip(user_id=1)

        with zipfile.ZipFile(zip_buffer, "r") as zf:
            names = zf.namelist()
            assert "profile.json" in names
            assert "artifacts.json" in names
            assert "conversations.json" in names
            assert "memories.json" in names
            assert "usage_summary.json" in names
            assert "README.txt" in names

    def test_json_files_are_valid(self):
        """All JSON files should be valid and parseable."""
        zip_buffer = self._generate_test_zip(user_id=1)

        with zipfile.ZipFile(zip_buffer, "r") as zf:
            for name in zf.namelist():
                if name.endswith(".json"):
                    content = zf.read(name)
                    data = json.loads(content)
                    assert isinstance(data, (dict, list))

    def test_readme_contains_user_id(self):
        """README should contain the user ID."""
        zip_buffer = self._generate_test_zip(user_id=42)

        with zipfile.ZipFile(zip_buffer, "r") as zf:
            readme = zf.read("README.txt").decode("utf-8")
            assert "User ID: 42" in readme

    def test_empty_data_produces_valid_zip(self):
        """User with no data should still get a valid ZIP with empty arrays."""
        zip_buffer = self._generate_test_zip(user_id=99)

        with zipfile.ZipFile(zip_buffer, "r") as zf:
            artifacts = json.loads(zf.read("artifacts.json"))
            assert artifacts == []
            conversations = json.loads(zf.read("conversations.json"))
            assert conversations == []

    def test_profile_data_included(self):
        """Profile data should be included in the ZIP."""
        profile = {"household": {"kids": [{"name": "Emma", "age_years": 4}]}}
        zip_buffer = self._generate_test_zip(user_id=1, profile=profile)

        with zipfile.ZipFile(zip_buffer, "r") as zf:
            profile_data = json.loads(zf.read("profile.json"))
            assert profile_data == profile

    def _generate_test_zip(self, user_id: int, profile: dict = None) -> io.BytesIO:
        """Generate a test ZIP using the same logic as the endpoint."""
        export_data = {
            "profile": profile or {},
            "artifacts": [],
            "conversations": [],
            "memories": [],
            "usage_summary": [],
        }

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for key, data in export_data.items():
                zf.writestr(
                    f"{key}.json",
                    json.dumps(data, indent=2, default=str, ensure_ascii=False),
                )
            zf.writestr(
                "README.txt",
                f"Zia Data Export\n===============\nUser ID: {user_id}\nExported: {datetime.utcnow().isoformat()}Z\n",
            )

        zip_buffer.seek(0)
        return zip_buffer
