# Phase 2, Step 2.6 — Lazy SQLAlchemy Engine Initialization (`SEC-F03`)

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Current Defect (Verified)
In `src/quantlab/api/db/session.py:13-14`:
```python
engine = create_engine(_get_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
```
Importing `quantlab.api.db.session` immediately parses `DATABASE_URL` and constructs a SQLAlchemy `Engine`, even when no database access occurs (e.g., module inspection, unit tests, `/health`, `/api/v1/instruments`).

*(Note: `SEC-F03` is **strictly distinct** from `SEC-F02` — `TrustedHostMiddleware` port stripping — which remains deferred to Phase 15 ingress/reverse-proxy controls.)*

## 2. Proposed Lazy Design (`OD-2.6-12`)
Replace module-level eager instantiation with thread-safe lazy initialization backed by an explicit reset/dispose lifecycle:

```python
# Design sketch only — NOT implemented
_lock = threading.Lock()
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None

def get_engine() -> Engine:
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = create_engine(
                    _get_database_url(),
                    pool_pre_ping=True,
                    future=True,
                )
    return _engine

def get_session_factory() -> sessionmaker[Session]:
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
    global _engine, _session_factory
    with _lock:
        if _engine is not None:
            _engine.dispose()
        _engine = None
        _session_factory = None
```

## 3. FastAPI Lifespan & Dependency Injection
- `create_app()` registers a FastAPI `lifespan` handler that calls `dispose_engine()` on shutdown (no connection opened on startup!).
- Request-scoped dependency `get_db_session() -> Iterator[Session]` yields a session from `get_session_factory()` and closes it in `finally`.
- Tests override `get_db_session` via `app.dependency_overrides` or pass an isolated `Engine`/`sessionmaker` directly into services — zero global-state leakage.
- Missing or blank `DATABASE_URL` raises a clear `RuntimeError("DATABASE_URL is not configured.")` **only** when `get_engine()` is first called, never on import.

## 4. Pool & Connection Parameters
- `pool_pre_ping=True` (stale-connection protection).
- `expire_on_commit=False` (prevents unintended lazy-load queries after commit when mapping to Pydantic DTOs).
- Production tuning parameters (`pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`) sourced optionally from `Settings` with safe defaults.

## 5. Required Verification Tests
1. Importing `quantlab.api.main` does **not** call `create_engine()` and leaves `_engine is None`.
2. Importing `quantlab.api.db.session` does **not** call `create_engine()` or connect to PostgreSQL.
3. Calling `/health` and `/api/v1/instruments` leaves `_engine is None`.
4. First call to `get_engine()` / `get_session_factory()` initializes the engine exactly once.
5. Repeated concurrent calls return the exact same `Engine` instance (no duplicate pools).
6. Calling `dispose_engine()` invokes `engine.dispose()` and resets cached references to `None`.
7. Tests can inject an isolated `Engine` / `sessionmaker` without touching global state.
8. Missing `DATABASE_URL` fails predictably on first DB access, not on import.
