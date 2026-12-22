"""Tier 2 tests verifying SEC-F03 lazy SQLAlchemy engine initialization."""

import importlib
import sys
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from quantlab.api.core.config import Settings
from quantlab.api.db import session as db_session


def test_importing_api_and_db_creates_no_engine() -> None:
    db_session.dispose_engine()
    assert db_session._engine is None
    assert db_session._session_factory is None

    for mod_name in ("quantlab.api.db.session", "quantlab.api.main"):
        sys.modules.pop(mod_name, None)

    with patch("sqlalchemy.create_engine") as mock_create:
        importlib.import_module("quantlab.api.db.session")
        importlib.import_module("quantlab.api.main")
        mock_create.assert_not_called()


def test_health_and_instruments_do_not_initialize_engine() -> None:
    from quantlab.api.main import app

    db_session.dispose_engine()
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/instruments").status_code == 200
        assert db_session._engine is None
        assert db_session._session_factory is None


def test_lazy_engine_singleton_reuse_and_disposal() -> None:
    db_session.dispose_engine()
    fake_engine = MagicMock()
    with patch.object(db_session, "create_engine", return_value=fake_engine) as mock_create:
        e1 = db_session.get_engine()
        e2 = db_session.get_engine()
        sf1 = db_session.get_session_factory()
        sf2 = db_session.get_session_factory()
        assert e1 is fake_engine
        assert e2 is fake_engine
        assert sf1 is sf2
        mock_create.assert_called_once()

    db_session.dispose_engine()
    fake_engine.dispose.assert_called_once()
    assert db_session._engine is None
    assert db_session._session_factory is None


def test_missing_database_url_fails_only_on_first_db_access() -> None:
    db_session.dispose_engine()
    empty_settings = Settings(app_env="production", _env_file=None) if False else None
    assert empty_settings is None
    with patch.object(db_session.settings, "database_url", None):
        assert db_session._engine is None
        with pytest.raises(RuntimeError, match="DATABASE_URL is not configured"):
            db_session.get_engine()
    with (
        patch.object(db_session.settings, "database_url", SecretStr("   ")),
        pytest.raises(RuntimeError, match="DATABASE_URL is not configured"),
    ):
        db_session.get_engine()
