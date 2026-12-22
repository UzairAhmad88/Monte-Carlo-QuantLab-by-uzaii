import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from quantlab.api.core.config import Settings
from quantlab.api.main import create_app

STRONG_TEST_SECRET = "Z9x8C7v6B5n4M3k2J1h0G9f8D7s6A5p4O3i2U1y0T9r8"
VALID_PROD_DB = "postgresql+psycopg://prod_user:Str0ng-Pr0d-P@ss!@db.quantlab.internal:5432/quantlab"


def _prod_kwargs(**overrides) -> dict:
    base = {
        "_env_file": None,
        "app_env": "production",
        "debug": False,
        "secret_key": STRONG_TEST_SECRET,
        "database_url": VALID_PROD_DB,
        "cors_origins": "https://app.quantlab.example",
        "cors_allow_credentials": True,
        "trusted_hosts": "api.quantlab.example",
    }
    base.update(overrides)
    return base


def test_valid_development_configuration():
    cfg = Settings(_env_file=None, app_env="development")
    assert cfg.app_env == "development"
    assert cfg.debug is False
    assert cfg.secret_key is None
    assert cfg.cors_origins == ["http://localhost:5173"]
    assert "localhost" in cfg.trusted_hosts
    assert cfg.database_url is not None


def test_valid_test_configuration_is_isolated():
    cfg = Settings(_env_file=None, app_env="test")
    assert cfg.app_env == "test"
    assert cfg.database_url is not None
    assert cfg.database_url.get_secret_value() == "sqlite:///:memory:"
    assert "testserver" in cfg.trusted_hosts


def test_valid_production_configuration():
    cfg = Settings(**_prod_kwargs())
    assert cfg.app_env == "production"
    assert cfg.debug is False
    assert cfg.cors_origins == ["https://app.quantlab.example"]
    assert cfg.trusted_hosts == ["api.quantlab.example"]


def test_invalid_environment_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging")


def test_missing_production_secret_rejected():
    with pytest.raises(ValidationError, match="SECRET_KEY is required in production"):
        Settings(**_prod_kwargs(secret_key=None))


@pytest.mark.parametrize(
    "weak_secret",
    [
        "change-me-please-now-1234567890-abcdef",
        "development-only-0123456789-abcdefghij",
        "secret-value-0123456789-abcdefghijklmn",
        "short-unique-1234",
        "a" * 40,
    ],
)
def test_weak_production_secret_rejected_without_leaking_value(weak_secret):
    with pytest.raises(ValidationError) as exc_info:
        Settings(**_prod_kwargs(secret_key=weak_secret))
    assert weak_secret not in str(exc_info.value)


def test_secret_and_database_url_not_exposed_in_repr():
    cfg = Settings(**_prod_kwargs())
    rendered = repr(cfg)
    assert STRONG_TEST_SECRET not in rendered
    assert VALID_PROD_DB not in rendered
    assert "Str0ng-Pr0d-P@ss!" not in rendered


def test_production_debug_mode_rejected():
    with pytest.raises(ValidationError, match="DEBUG must be False in production"):
        Settings(**_prod_kwargs(debug=True))


def test_production_sqlite_and_dev_password_database_rejected_without_leak():
    with pytest.raises(ValidationError, match="SQLite"):
        Settings(**_prod_kwargs(database_url="sqlite:///./prod.db"))

    dev_pw_url = "postgresql+psycopg://prod:quantlab_dev_password@db.example:5432/quantlab"
    with pytest.raises(ValidationError, match="placeholder password") as exc_info:
        Settings(**_prod_kwargs(database_url=dev_pw_url))
    assert "quantlab_dev_password" not in str(exc_info.value)


def test_wildcard_cors_with_credentials_rejected():
    with pytest.raises(ValidationError, match="CORS_ORIGINS cannot contain '\\*'"):
        Settings(
            _env_file=None,
            app_env="development",
            cors_origins="*",
            cors_allow_credentials=True,
        )


@pytest.mark.parametrize(
    "bad_origin",
    [
        "ftp://app.quantlab.example",
        "https://app.quantlab.example/",
        "https://app.quantlab.example/api",
        "https://*.quantlab.example",
    ],
)
def test_invalid_cors_origin_format_rejected(bad_origin):
    with pytest.raises(ValidationError, match="Invalid CORS origin"):
        Settings(_env_file=None, app_env="development", cors_origins=bad_origin)


def test_production_cors_rejects_http_and_localhost_and_empty():
    with pytest.raises(ValidationError, match="https://"):
        Settings(**_prod_kwargs(cors_origins="http://app.quantlab.example"))
    with pytest.raises(ValidationError, match="Localhost"):
        Settings(**_prod_kwargs(cors_origins="https://localhost:5173"))
    with pytest.raises(ValidationError, match="explicitly configured"):
        Settings(**_prod_kwargs(cors_origins=""))
    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(**_prod_kwargs(cors_origins="*", cors_allow_credentials=False))


def test_production_trusted_hosts_rejects_empty_and_wildcards_and_schemes():
    with pytest.raises(ValidationError, match="explicitly configured"):
        Settings(**_prod_kwargs(trusted_hosts=""))
    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(**_prod_kwargs(trusted_hosts="*"))
    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(**_prod_kwargs(trusted_hosts="*.quantlab.example"))
    with pytest.raises(ValidationError, match="hostname only"):
        Settings(**_prod_kwargs(trusted_hosts="https://api.quantlab.example"))


def test_cors_and_trusted_hosts_json_list_parsing():
    cfg = Settings(
        **_prod_kwargs(
            cors_origins='["https://a.quantlab.example", "https://b.quantlab.example"]',
            trusted_hosts='["api.quantlab.example", "api2.quantlab.example"]',
        )
    )
    assert cfg.cors_origins == ["https://a.quantlab.example", "https://b.quantlab.example"]
    assert cfg.trusted_hosts == ["api.quantlab.example", "api2.quantlab.example"]


def test_trusted_host_middleware_accepts_valid_and_rejects_invalid():
    cfg = Settings(**_prod_kwargs(trusted_hosts="api.quantlab.example"))
    client = TestClient(create_app(cfg))

    ok = client.get("/health", headers={"host": "api.quantlab.example"})
    assert ok.status_code == 200
    assert ok.json() == {"status": "ok"}

    bad = client.get("/health", headers={"host": "evil.attacker.example"})
    assert bad.status_code == 400


def test_cors_middleware_allows_configured_and_blocks_disallowed_origin():
    cfg = Settings(
        **_prod_kwargs(
            cors_origins="https://app.quantlab.example",
            trusted_hosts="api.quantlab.example",
        )
    )
    client = TestClient(create_app(cfg))

    allowed = client.get(
        "/health",
        headers={
            "host": "api.quantlab.example",
            "origin": "https://app.quantlab.example",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://app.quantlab.example"
    assert allowed.headers.get("access-control-allow-credentials") == "true"

    disallowed = client.get(
        "/health",
        headers={
            "host": "api.quantlab.example",
            "origin": "https://evil.attacker.example",
        },
    )
    assert disallowed.status_code == 200
    assert "access-control-allow-origin" not in disallowed.headers


def test_root_and_instruments_preserved_with_create_app():
    cfg = Settings(_env_file=None, app_env="test")
    client = TestClient(create_app(cfg))

    root = client.get("/")
    assert root.status_code == 200
    assert root.json() == {"name": "Monte Carlo QuantLab API", "docs": "/docs"}

    instruments = client.get("/api/v1/instruments")
    assert instruments.status_code == 200
    assert len(instruments.json()) == 7  # ADR-006 v1 universe (AAPL, EURUSD removed)
