# Phase 1, Step 1.5 — Configuration and Security Hardening Implementation

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Scope | Environment-driven settings, secret validation, CORS & Host-header hardening, test coverage |
| Dependencies added | **None** (`pyproject.toml` and `uv.lock` unchanged) |
| Import-linter status | **11 kept, 0 broken** |
| Status | **COMPLETE — AWAITING OWNER REVIEW** |

---

## 1. Security Weaknesses Discovered (Pre-Step 1.5)

1. **`secret_key` defaulted to `"development-only-change-me"` unconditionally** in all environments as a plain `str` (leaking in `repr()`).
2. **`app_env` was an unvalidated `str`** allowing arbitrary environment typos to silently skip production checks.
3. **`database_url` embedded `"quantlab_dev_password"`** unconditionally in all environments as a plain `str`.
4. **Hard-coded CORS origins** (`allow_origins=["http://localhost:5173"]`) in `src/quantlab/api/main.py` ignored `CORS_ORIGINS`.
5. **No `TrustedHostMiddleware`** — API accepted arbitrary `Host` headers.
6. **Overbroad CORS headers** (`allow_headers=["*"]`).
7. **Missing environment separation** for `development`, `test`, and `production`.

---

## 2. Implemented Architecture

### 2.1 Centralized settings (`src/quantlab/api/core/config.py`)

Uses the already-installed `pydantic-settings` (`BaseSettings`) with `NoDecode` list fields (`cors_origins`, `trusted_hosts`) accepting either comma-separated strings or JSON arrays.

- **Sensitive fields stored as `SecretStr`:** `secret_key` and `database_url` never appear in `repr(settings)`, `str(settings)`, or Pydantic validation error messages.
- **Note on `SECRET_KEY`:** No authentication or token-signing feature exists in Step 1.5; `SECRET_KEY` is validated now so future auth/session signing (Phase 13) cannot ship with an insecure default.
- **Safe environment separation (`development`, `test`, `production`):**
  - `development`: defaults to local `CORS_ORIGINS=["http://localhost:5173"]`, `TRUSTED_HOSTS=["localhost", "127.0.0.1", "testserver"]`, local Postgres dev URL, `debug=False`, `secret_key=None`.
  - `test`: defaults to isolated `sqlite:///:memory:` DB URL, `TRUSTED_HOSTS=["testserver", "localhost", "127.0.0.1"]`, `debug=False`, `secret_key=None`. Tests pass `_env_file=None` so a developer's `.env` cannot leak in.
  - `production`: **strict fail-fast validation** — requires explicit `SECRET_KEY` (≥ 32 chars, ≥ 10 distinct chars, no placeholder markers), explicit non-SQLite `DATABASE_URL` (rejects `quantlab_dev_password`), `DEBUG=False`, explicit non-empty `https://` non-localhost `CORS_ORIGINS` (no `*`), and explicit non-empty non-wildcard `TRUSTED_HOSTS`.
- **Cross-environment rules:** rejects `*` in `CORS_ORIGINS` whenever `CORS_ALLOW_CREDENTIALS=True`; validates origin format and `TRUSTED_HOSTS` hostname-only format; validates `API_PREFIX`.

### 2.2 Middleware & app factory (`src/quantlab/api/main.py`)

- Introduced `create_app(app_settings: Settings | None = None) -> FastAPI` with module-level `app = create_app()` preserving full compatibility with `uvicorn quantlab.api.main:app` and `from quantlab.api.main import app`.
- `CORSMiddleware`: driven by `cfg.cors_origins`, `cfg.cors_allow_credentials`, `allow_methods=["GET", "POST"]`, tightened `allow_headers=["Authorization", "Content-Type"]`.
- `TrustedHostMiddleware`: added **after** `CORSMiddleware` so Starlette executes it **outermost**, rejecting invalid `Host` headers (`400`) before CORS processing.

### 2.3 Database session (`src/quantlab/api/db/session.py`)

- Reads `settings.database_url.get_secret_value()` via `_get_database_url()` with a clear `RuntimeError` when unset (never echoes credentials). Existing `engine` and `SessionLocal` behavior preserved.

---

## 3. Environment-Variable Reference (`.env.example`)

| Variable | Type | Dev Default | Test Default | Production Requirement |
|---|---|---|---|---|
| `APP_ENV` | `development \| test \| production` | `development` | `test` | `production` |
| `APP_NAME` | `str` | `Monte Carlo QuantLab` | `Monte Carlo QuantLab` | Optional |
| `DEBUG` | `bool` | `false` | `false` | Must be `false` |
| `API_VERSION` | `str` | `0.1.0` | `0.1.0` | Optional |
| `API_PREFIX` | `str` | `/api/v1` | `/api/v1` | Starts with `/`, no trailing `/` |
| `DATABASE_URL` | `SecretStr` | Local dev Postgres | `sqlite:///:memory:` | Required, non-SQLite, no dev password |
| `REDIS_URL` | `str \| None` | `None` (example: localhost) | `None` | Optional (future) |
| `SECRET_KEY` | `SecretStr` | `None` | `None` | Required, ≥32 chars, ≥10 distinct, no placeholders |
| `CORS_ORIGINS` | CSV or JSON list | `["http://localhost:5173"]` | `["http://localhost:5173"]` | Required, `https://` only, no localhost, no `*` |
| `CORS_ALLOW_CREDENTIALS` | `bool` | `true` | `true` | Cannot pair with `*` |
| `TRUSTED_HOSTS` | CSV or JSON list | `["localhost","127.0.0.1","testserver"]` | `["testserver","localhost","127.0.0.1"]` | Required, explicit hostnames, no `*` / `*.` |

### Generating a secure secret locally

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 4. Test Placement Decision

Configuration and middleware tests were placed in `tests/integration/test_config_security.py` (rather than `tests/unit/`) to preserve the ADR-014 `unit_tests_isolation` contract forbidding `quantlab.api`, `fastapi`, and `starlette` imports from `tests/unit/`.

---

## 5. Known Limitations

- No authentication, authorization, JWT handling, rate limiting, or audit logging implemented (scheduled for Phase 13).
- `src/quantlab/api/db/session.py` still creates the SQLAlchemy engine at import time (pre-existing behavior; untouched by Step 1.5 scope).
- Existing pandas-3 timestamp-resolution failure (`tests/unit/test_market_data.py::test_valid_ohlcv`) remains intentionally unfixed (Step 1.6).
- Frontend `ImportMeta.env` build error remains intentionally unfixed (Step 1.7).
