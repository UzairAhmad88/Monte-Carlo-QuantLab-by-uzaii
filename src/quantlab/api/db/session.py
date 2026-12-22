"""Lazy SQLAlchemy 2.x engine and session-factory lifecycle (SEC-F03 / OD-2.6-12).

No engine, pool, or database connection is created at module import time.
Resources are initialized on first explicit database access and disposed
cleanly on shutdown via ``dispose_engine()``.
"""

import threading
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from quantlab.api.core.config import settings
from quantlab.api.core.lifecycle import register_shutdown_hook

_lock = threading.Lock()
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _get_database_url() -> str:
    if settings.database_url is None or not settings.database_url.get_secret_value().strip():
        raise RuntimeError("DATABASE_URL is not configured.")
    return settings.database_url.get_secret_value().strip()


def get_engine() -> Engine:
    """Return the lazily initialized singleton SQLAlchemy ``Engine``."""
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = create_engine(
                    _get_database_url(),
                    pool_pre_ping=True,
                    future=True,
                )
                register_shutdown_hook(dispose_engine)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the lazily initialized ``sessionmaker`` bound to ``get_engine()``."""
    global _session_factory
    if _session_factory is None:
        with _lock:
            if _session_factory is None:
                _session_factory = sessionmaker(
                    bind=get_engine(),
                    autoflush=False,
                    autocommit=False,
                    expire_on_commit=False,
                )
    return _session_factory


def dispose_engine() -> None:
    """Dispose the cached engine pool (if initialized) and clear references."""
    global _engine, _session_factory
    with _lock:
        if _engine is not None:
            _engine.dispose()
        _engine = None
        _session_factory = None


def get_db_session() -> Iterator[Session]:
    """FastAPI dependency yielding a request-scoped SQLAlchemy ``Session``."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
