# Phase 1, Step 1.5 — Validation Evidence

Executed on 2026-12-21 with frozen lockfile resolution (`uv run --frozen --extra dev`).

---

## 1. Configuration & Security Tests

```text
$ uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v
24 passed, 1 warning in 1.24s
EXIT_CODE=0
```

Verified behaviors:
- Valid `development`, `test` (isolated `sqlite:///:memory:`), and `production` configs.
- Invalid `app_env` (`"staging"`) rejected.
- Missing production `SECRET_KEY` rejected.
- Weak/placeholder/short/low-entropy production secrets rejected **without leaking** the secret value.
- `repr(settings)` hides both `secret_key` and `database_url`.
- `DEBUG=True` in production rejected.
- SQLite and `quantlab_dev_password` database URLs rejected in production **without leaking** the password.
- Wildcard CORS (`*`) with `CORS_ALLOW_CREDENTIALS=True` rejected.
- Invalid CORS origin formats (`ftp://`, trailing slash, path, wildcard subdomain) rejected.
- Production CORS rejects `http://`, `localhost`, empty, and `*`.
- Production `TRUSTED_HOSTS` rejects empty, `*`, `*.example`, and `https://` scheme entries.
- JSON-array parsing for `CORS_ORIGINS` and `TRUSTED_HOSTS`.
- `TrustedHostMiddleware`: valid `Host` → `200`, invalid `Host` → `400`.
- `CORSMiddleware`: allowed `Origin` gets `access-control-allow-origin` + `access-control-allow-credentials: true`; disallowed `Origin` receives no `access-control-allow-origin` header.
- Existing `/` and `/api/v1/instruments` endpoints work via `create_app()`.

---

## 2. Full Backend Regression Suite

```text
$ uv run --frozen --extra dev pytest -v
collected 34 items
1 failed, 33 passed, 1 warning in 2.13s
FAILED tests/unit/test_market_data.py::test_valid_ohlcv - AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
```

- **24 new tests:** 24 passed, 0 failed.
- **10 pre-existing tests:** 9 passed, 1 failed (exact baseline unchanged).

---

## 3. Import-Linter Check (ADR-014)

```text
$ uv run --frozen --extra dev lint-imports
Analyzed 51 files, 45 dependencies.
Contracts: 11 kept, 0 broken.
EXIT_CODE=0
```

---

## 4. API Smoke Tests

```text
/health: 200 {'status': 'ok'}
/api/v1/instruments: 200 9
/: 200 {'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}
```
