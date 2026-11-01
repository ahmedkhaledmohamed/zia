"""Shared test fixtures for gateway tests."""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import fastapi  # noqa: F401 -- load framework telemetry before optional dependency stubs
import pytest

# ---------------------------------------------------------------------------
# Pre-stub heavy dependencies so that importing gateway route modules does not
# require a live database, Redis, or real JWT keys.  These stubs must be set
# BEFORE any gateway modules are imported.
# ---------------------------------------------------------------------------

# 1. Provide dummy JWT keys so gateway.auth.jwt_service doesn't crash.
os.environ.setdefault(
    "JWT_PRIVATE_PEM",
    "-----BEGIN PRIVATE KEY-----\nMC4CAQAwBQYDK2VwBCIEIBk=\n-----END PRIVATE KEY-----",
)
os.environ.setdefault(
    "JWT_PUBLIC_PEM",
    "-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEA\n-----END PUBLIC KEY-----",
)

# 2. Stub the entire gateway.db.session module so SQLAlchemy never tries to
#    create a real engine (which requires psycopg + a live Postgres).
import types as _types

_session_mod = _types.ModuleType("gateway.db.session")
_session_mod.SessionLocal = MagicMock()
_session_mod.engine = MagicMock()
sys.modules["gateway.db.session"] = _session_mod

# Also stub gateway.db so its __init__ doesn't re-import session.
_db_mod = _types.ModuleType("gateway.db")
_db_mod.__path__ = [str(Path(__file__).parents[1] / "gateway" / "db")]
_db_mod.SessionLocal = _session_mod.SessionLocal
_db_mod.engine = _session_mod.engine
_db_mod.Base = MagicMock()
sys.modules["gateway.db"] = _db_mod

# Stub gateway.db.base which is imported by models.
_db_base_mod = _types.ModuleType("gateway.db.base")
_db_base_mod.Base = MagicMock()
sys.modules["gateway.db.base"] = _db_base_mod

# Stub gateway.db.models (imported by usage.py).
_db_models_mod = _types.ModuleType("gateway.db.models")
_db_models_mod.AgentRun = MagicMock()
_db_models_mod.User = MagicMock()
_db_models_mod.Feedback = MagicMock()
_db_models_mod.RunMetric = MagicMock()
sys.modules["gateway.db.models"] = _db_models_mod

# Stub psycopg itself (imported by gateway.store modules).
if "psycopg" not in sys.modules:
    _psycopg_mock = MagicMock()
    _psycopg_mock.__version__ = "3.99.0"
    sys.modules["psycopg"] = _psycopg_mock
    sys.modules["psycopg.pool"] = _psycopg_mock
    sys.modules["psycopg._psycopg"] = _psycopg_mock

# 3. Stub requests (needed by gateway.auth.apple_verify).
if "requests" not in sys.modules:
    sys.modules["requests"] = MagicMock()

# 4. Stub redis.
if "redis" not in sys.modules:
    sys.modules["redis"] = MagicMock()

# 5. Stub sentry_sdk.
if "sentry_sdk" not in sys.modules:
    sys.modules["sentry_sdk"] = MagicMock()

# 6. Stub structlog / observability helpers that are optional.
if "structlog" not in sys.modules:
    _structlog_mock = MagicMock()
    _structlog_mock.get_logger = MagicMock(return_value=MagicMock())
    sys.modules["structlog"] = _structlog_mock

# 7. Stub gateway service modules that require Python 3.10+ syntax or heavy deps.
_service_stubs = [
    "gateway.services.instacart",
]
for _svc in _service_stubs:
    if _svc not in sys.modules:
        _svc_mock = MagicMock()
        sys.modules[_svc] = _svc_mock

# 8. Stub heavy transitive dependencies that the route modules pull in.
#    Rather than chasing every leaf dependency, we stub entire gateway sub-packages
#    that are not needed for route-level tests.
#
#    IMPORTANT: numpy must expose a real bool_ type (not MagicMock) because
#    pytest.approx() internally calls isinstance(val, np.bool_).  A MagicMock
#    as the second arg to isinstance() raises TypeError.
_heavy_modules = [
    # AI provider SDKs
    "openai", "anthropic", "together",
    # Rate limiting
    "fastapi_limiter", "fastapi_limiter.depends",
    # Email validation (pydantic[email])
    "email_validator",
    # Observability / telemetry
    "opentelemetry", "opentelemetry.sdk", "opentelemetry.trace",
    "opentelemetry.sdk.trace", "opentelemetry.sdk.resources",
    "opentelemetry.instrumentation", "opentelemetry.instrumentation.fastapi",
    "opentelemetry.exporter", "opentelemetry.exporter.otlp",
    "opentelemetry.exporter.otlp.proto", "opentelemetry.exporter.otlp.proto.grpc",
    "opentelemetry.exporter.otlp.proto.grpc.trace_exporter",
    "prometheus_client", "orjson", "yaml",
    # Vector DB
    "pgvector", "pgvector.sqlalchemy",
    # Scientific -- numpy handled separately below
    "scipy",
    # RAGAS / eval
    "ragas",
]
for _mod_name in _heavy_modules:
    if _mod_name not in sys.modules:
        sys.modules[_mod_name] = MagicMock()

# Stub numpy with real types so isinstance() checks work.
# pytest.approx() internally calls isinstance(val, np.bool_); a MagicMock
# as the second arg to isinstance() raises TypeError.
if "numpy" not in sys.modules:

    class _NumpyStub(_types.ModuleType):
        """Minimal numpy stub that exposes real types for isinstance() checks."""

        bool_ = bool
        ndarray = type("ndarray", (), {})
        floating = float
        complexfloating = complex
        integer = int
        number = (int, float, complex)

        def __getattr__(self, name):
            # Any attribute not explicitly defined falls back to a MagicMock.
            return MagicMock()

    sys.modules["numpy"] = _NumpyStub("numpy")


@pytest.fixture
def mock_db():
    """Mock SQLAlchemy session."""
    return MagicMock()


@pytest.fixture
def mock_llm_response():
    """Factory for mocking LLM responses."""
    def _make(content="Test response", model="gpt-4o-mini"):
        mock = MagicMock()
        mock.content = content
        mock.model = model
        mock.usage = {"total_tokens": 100}
        return mock
    return _make


@pytest.fixture
def sample_profile():
    """Standard test profile with 2 kids, peanut allergy."""
    return {
        "user_id": 1,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Emma", "age_years": 4, "dietary_restrictions": ["peanuts"]},
                {"name": "Jake", "age_years": 7, "dietary_restrictions": []}
            ],
            "children": [
                {"name": "Emma", "age": 4, "dietary_restrictions": ["peanuts"]},
                {"name": "Jake", "age": 7, "dietary_restrictions": []}
            ],
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts"],
                "preferred_cuisines": ["italian", "mexican"]
            },
            "notifications": {
                "quiet_start": "21:30",
                "quiet_end": "07:00"
            },
            "schedule": {
                "preferred_bedtime": "19:30"
            }
        },
        "pantry": {"items": {"produce": ["tomatoes", "onions"], "protein": ["chicken"]}}
    }


@pytest.fixture
def sample_profile_multi_allergy():
    """Profile with multiple simultaneous allergies."""
    return {
        "user_id": 2,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Lily", "age_years": 5, "dietary_restrictions": ["peanuts", "milk", "eggs"]},
            ],
            "children": [
                {"name": "Lily", "age": 5, "dietary_restrictions": ["peanuts", "milk", "eggs"]},
            ],
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts", "milk", "eggs"],
                "preferred_cuisines": ["mediterranean"]
            },
        },
        "pantry": {"items": {}},
    }


@pytest.fixture
def sample_profile_no_allergies():
    """Profile with no allergies at all."""
    return {
        "user_id": 3,
        "household": {
            "adults": [{"name": "Test Parent", "role": "parent"}],
            "kids": [
                {"name": "Sam", "age_years": 6, "dietary_restrictions": []},
            ],
            "children": [
                {"name": "Sam", "age": 6, "dietary_restrictions": []},
            ],
        },
        "preferences": {
            "diet": {
                "allergies": [],
                "preferred_cuisines": ["japanese"]
            },
        },
        "pantry": {"items": {}},
    }
# Test run 20260407-090737
