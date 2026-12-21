# Phase 1, Step 1.5 — Independent Security Review

| Field | Value |
|---|---|
| Review date | 2026-12-21 |
| Role | Independent Principal Application Security Engineer & Python Backend Architect |
| Type | Read-only security audit (zero source/test/dependency/lockfile/ADR changes) |
| Executive verdict | **`ACCEPT WITH CONDITIONS`** (no blocking defects; 3 low/informational notes for future phases) |

---

## 1. Files Inspected

- `src/quantlab/api/core/config.py`
- `src/quantlab/api/db/session.py`
- `src/quantlab/api/main.py`
- `tests/integration/test_config_security.py`
- `tests/integration/test_api.py`
- `.env.example`
- `.gitignore`
- `docs/phase-1/STEP_1_5_IMPLEMENTATION.md`
- `docs/phase-1/STEP_1_5_VALIDATION.md`
- `docs/audits/PHASE_1_STEP_1_5_IMPLEMENTATION_AUDIT.md`
- `docs/architecture/SECURITY_ARCHITECTURE.md`
- `pyproject.toml`
- `uv.lock` (SHA-256 verified)

---

## 2. Security Findings Summary

| ID | Severity | Finding | Action |
|---|---|---|---|
| SEC-F01 | Informational | Module-level `settings = Settings()` in `config.py` reads `.env` at import time. Existing tests in `test_config_security.py` safely pass `_env_file=None`, but future tests importing the global singleton while a developer `.env` exists could inherit local values. | Non-blocking; future tests should inject `Settings(_env_file=None)` via `create_app()`. |
| SEC-F02 | Low | Starlette's `TrustedHostMiddleware` strips port numbers during hostname matching, so `Host: api.prod.example:9999` returns `200` when `api.prod.example` is allowed. | Non-blocking (standard Starlette behavior); enforce port termination at the reverse proxy/ingress in production (Phase 15). |
| SEC-F03 | Informational | `src/quantlab/api/db/session.py` calls `create_engine(...)` at module import time (pre-existing). Currently unimported anywhere in `src/` or `tests/`, so zero runtime side effects today. | Non-blocking; consider lazy engine initialization when DB models are introduced in Phase 2. |

No high, critical, or medium security defects were found.

---

## 3. Secret-Management Analysis

- **Production requirement:** `SECRET_KEY` is required in `production`; missing, empty, or whitespace-only values are rejected cleanly.
- **Adversarial probes executed:**
  - `'   CHANGE-ME-1234567890-abcdefghijklmnop   '` → **REJECTED** (`leaks=False`): `SECRET_KEY appears to be an insecure placeholder value.`
  - `' ' * 40` → **REJECTED** (`leaks=False`): `SECRET_KEY must be explicitly set and non-empty in production.`
  - `'AbCdEfGhIjKlMnOpQrStUvWxYz012345'` (32 unique chars) → **ACCEPTED** (`repr leaks=False`).
  - `'k9P2mX7qL4vR8tW1yN5zB3cF6hJ0dG9sA4eU7iO2pQ5rT8uV'` → **ACCEPTED** (`repr leaks=False`).
- **Leakage checks:** `repr(settings)`, `str(settings.model_dump())`, and Pydantic `ValidationError` strings all return **`False`** for secret and DB-password leakage (`SecretStr` handled correctly).
- **Diagnostics:** No endpoint exposes settings or secrets.

---

## 4. CORS & Host-Header Verification

### CORS Preflight `OPTIONS` Probes (`create_app(prod_settings)`)

| Probe | Status | Key Result |
|---|---|---|
| Allowed origin + `GET` + `Authorization, Content-Type` | **`200`** | Returns `access-control-allow-origin: https://app.prod.example`, `access-control-allow-credentials: true`, `access-control-allow-methods: GET, POST` |
| Disallowed origin `https://evil.example` + `GET` | **`400`** | **No** `access-control-allow-origin` header returned |
| Allowed origin + disallowed method `DELETE` | **`400`** | Preflight rejected |
| Allowed origin + disallowed header `X-Evil-Header` | **`400`** | Preflight rejected |

Wildcard `*` with credentials, malformed origins, `http://` in production, and `localhost` in production are all rejected by validation tests.

### `TrustedHostMiddleware` Probes (`allowed_hosts=['api.prod.example']`)

| `Host` Header | Status | Note |
|---|---|---|
| `api.prod.example` | `200` | Exact match accepted |
| `api.prod.example:443` | `200` | Standard HTTPS port accepted |
| `api.prod.example:9999` | `200` | Starlette strips port (SEC-F02) |
| `API.PROD.EXAMPLE` | `200` | Case-insensitive match per RFC 9110 |
| `api.prod.example.` | `400` | Trailing dot rejected |
| `evil.example` | `400` | Unauthorized host rejected |

Middleware order confirmed: `TrustedHostMiddleware` is added **after** `CORSMiddleware`, so Starlette executes it **outermost**.

---

## 5. Environment Isolation & Configuration Scope

- `development`, `test`, and `production` validated independently with `Environment = Literal["development", "test", "production"]`.
- `DEBUG=True` is rejected in `production`.
- `test` defaults to isolated `sqlite:///:memory:`.
- **Unused settings audit:**
  - `redis_url`: defined as `str | None = None`, unused in `src/` (intentional future placeholder for ADR-009 job broker).
  - `secret_key`: validated in `production`, unused in `src/` (explicitly documented forward-hardening for Phase 13 auth/JWT).

---

## 6. Database Safety Assessment

- `production` requires explicit `DATABASE_URL`, rejects `sqlite*` URLs, and rejects `quantlab_dev_password` without leaking credentials.
- `session.py` raises `RuntimeError` if `database_url` is unset and does not print credentials.
- Import-time `create_engine` (SEC-F03) is pre-existing and currently unimported; no redesign warranted in Step 1.5.

---

## 7. Test & Tooling Execution Evidence

| Command | Result |
|---|---|
| `uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v` | **`24 passed, 1 warning in 1.08s`** (`EXIT_CODE=0`) |
| `uv run --frozen --extra dev pytest -v` | **`1 failed, 33 passed, 1 warning in 3.47s`** (`EXIT_CODE=1`) — exact known pandas-3 baseline failure `tests/unit/test_market_data.py::test_valid_ohlcv` |
| `uv run --frozen --extra dev lint-imports` | **`Analyzed 51 files, 45 dependencies. Contracts: 11 kept, 0 broken.`** (`EXIT_CODE=0`) |
| API smoke tests (`TestClient(app)`) | `/health` → `200 {'status': 'ok'}`, `/api/v1/instruments` → `200` (9 items), `/` → `200 {'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}` |

---

## 8. Acceptance Criteria (`SEC-01`–`SEC-15`)

| ID | Status | Notes |
|---|---|---|
| SEC-01 | PASS | No insecure production secret default |
| SEC-02 | PASS | Production fails safely when secret missing/weak |
| SEC-03 | PASS | No hard-coded production CORS origins |
| SEC-04 | PASS | Wildcard CORS + credentials rejected |
| SEC-05 | PASS | Explicit non-wildcard production trusted hosts required |
| SEC-06 | PASS | Invalid `Host` headers rejected (`400`) |
| SEC-07 | PASS | `development`, `test`, `production` separated (see SEC-F01 note) |
| SEC-08 | PASS | DB credentials environment-driven; SQLite/dev password blocked in prod |
| SEC-09 | PASS | `SecretStr` prevents leakage in `repr`, `model_dump`, and errors |
| SEC-10 | PASS | 24/24 config & security tests pass |
| SEC-11 | PASS | `/health`, `/api/v1/instruments`, `/` all return `200` |
| SEC-12 | PASS | 11/11 `import-linter` contracts pass |
| SEC-13 | PASS | `uv.lock` SHA-256 unchanged (`337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B`) |
| SEC-14 | PASS | Docs match implementation |
| SEC-15 | PASS | `.env` ignored (`.gitignore:1:.env`); no staging, commit, remote, or push |

---

## 9. Defects Requiring Immediate Correction

**None.** SEC-F01, SEC-F02, and SEC-F03 are low/informational notes appropriate for future phases (Phase 2 / Phase 15) and test discipline.

---

## 10. Changed-File Inventory & Git State

- **Created (only file in this read-only audit):** `docs/phase-1/STEP_1_5_INDEPENDENT_REVIEW.md`
- **Untouched:** all `src/`, `tests/`, `pyproject.toml`, `uv.lock`, `.importlinter`, `.env.example`, `.gitignore`, ADRs, CI workflows.
- **Git state:** `## No commits yet on main` (16 untracked top-level entries), nothing staged, no remote, nothing committed or pushed.

---

## 11. Recommendation

**`ACCEPT WITH CONDITIONS`** — accept Step 1.5 and proceed to Step 1.6 once the owner approves, keeping SEC-F01 (always pass `_env_file=None` in tests), SEC-F02 (proxy port enforcement in Phase 15), and SEC-F03 (lazy DB engine creation in Phase 2) tracked for their respective phases.
