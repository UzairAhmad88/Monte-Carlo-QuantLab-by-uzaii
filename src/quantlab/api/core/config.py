from __future__ import annotations

from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

Environment = Literal["development", "test", "production"]

_INSECURE_SECRET_MARKERS = (
    "change-me",
    "changeme",
    "replace-this",
    "development-only",
    "dev-secret",
    "development-secret",
    "default",
    "example",
    "placeholder",
    "secret",
    "password",
)

_MIN_PRODUCTION_SECRET_LENGTH = 32
_MIN_PRODUCTION_SECRET_DISTINCT_CHARS = 10
_DEV_PLACEHOLDER_DB_PASSWORD = "quantlab_dev_password"
_DEV_DEFAULT_DATABASE_URL = "postgresql+psycopg://quantlab:quantlab_dev_password@localhost:5432/quantlab"
_TEST_DEFAULT_DATABASE_URL = "sqlite:///:memory:"
_DEV_DEFAULT_CORS_ORIGINS = ["http://localhost:5173"]
_DEV_DEFAULT_TRUSTED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
_TEST_DEFAULT_TRUSTED_HOSTS = ["testserver", "localhost", "127.0.0.1"]


def _parse_str_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        if raw.startswith("[") and raw.endswith("]"):
            import json

            parsed = json.loads(raw)
            if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
                raise ValueError("Expected a JSON list of strings.")
            return [item.strip() for item in parsed if item.strip()]
        return [item.strip() for item in raw.split(",") if item.strip()]
    if isinstance(value, (list, tuple)):
        if not all(isinstance(item, str) for item in value):
            raise ValueError("Expected a sequence of strings.")
        return [item.strip() for item in value if item.strip()]
    raise ValueError("Expected a comma-separated string or list of strings.")


def _validate_origin_format(origin: str) -> None:
    if origin == "*":
        return
    if "*" in origin:
        raise ValueError(f"Invalid CORS origin '{origin}': wildcards are not permitted in hostnames.")
    if origin.endswith("/"):
        raise ValueError(f"Invalid CORS origin '{origin}': trailing slash is not allowed.")
    parsed = urlparse(origin)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid CORS origin '{origin}': must be an http(s)://host[:port] URL.")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError(f"Invalid CORS origin '{origin}': must not contain a path, query, or fragment.")


def _is_local_host(host: str) -> bool:
    normalized = host.split(":")[0].strip("[]").lower()
    return normalized in {"localhost", "127.0.0.1", "::1"}


def _validate_secret_strength(secret_value: str) -> None:
    if not secret_value or not secret_value.strip():
        raise ValueError("SECRET_KEY must be explicitly set and non-empty in production.")
    lowered = secret_value.strip().lower()
    if any(marker in lowered for marker in _INSECURE_SECRET_MARKERS):
        raise ValueError("SECRET_KEY appears to be an insecure placeholder value.")
    if len(secret_value) < _MIN_PRODUCTION_SECRET_LENGTH:
        raise ValueError(
            f"SECRET_KEY must be at least {_MIN_PRODUCTION_SECRET_LENGTH} characters long in production."
        )
    if len(set(secret_value)) < _MIN_PRODUCTION_SECRET_DISTINCT_CHARS:
        raise ValueError(
            f"SECRET_KEY must contain at least {_MIN_PRODUCTION_SECRET_DISTINCT_CHARS} distinct characters."
        )


class Settings(BaseSettings):
    """Centralized, environment-validated application settings.

    Note on SECRET_KEY: No authentication or token-signing feature exists in Step 1.5.
    SECRET_KEY is validated now so future session/JWT signing (Phase 13) cannot ship
    with an insecure default secret.
    """

    app_name: str = "Monte Carlo QuantLab"
    app_env: Environment = "development"
    debug: bool = False
    api_version: str = "0.1.0"
    api_prefix: str = "/api/v1"

    secret_key: SecretStr | None = None
    database_url: SecretStr | None = None
    redis_url: str | None = None

    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    cors_allow_credentials: bool = True
    trusted_hosts: Annotated[list[str], NoDecode] = Field(default_factory=list)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("cors_origins", "trusted_hosts", mode="before")
    @classmethod
    def _parse_list_fields(cls, value: object) -> list[str]:
        return _parse_str_list(value)

    @field_validator("api_prefix")
    @classmethod
    def _validate_api_prefix(cls, value: str) -> str:
        if value and not value.startswith("/"):
            raise ValueError("API_PREFIX must start with '/'.")
        if len(value) > 1 and value.endswith("/"):
            raise ValueError("API_PREFIX must not end with '/'.")
        return value

    @model_validator(mode="after")
    def _apply_defaults_and_validate_security(self) -> "Settings":
        # Apply safe environment-specific defaults only when unset.
        if self.app_env == "development":
            if self.database_url is None:
                self.database_url = SecretStr(_DEV_DEFAULT_DATABASE_URL)
            if not self.cors_origins:
                self.cors_origins = list(_DEV_DEFAULT_CORS_ORIGINS)
            if not self.trusted_hosts:
                self.trusted_hosts = list(_DEV_DEFAULT_TRUSTED_HOSTS)
        elif self.app_env == "test":
            if self.database_url is None:
                self.database_url = SecretStr(_TEST_DEFAULT_DATABASE_URL)
            if not self.cors_origins:
                self.cors_origins = list(_DEV_DEFAULT_CORS_ORIGINS)
            if not self.trusted_hosts:
                self.trusted_hosts = list(_TEST_DEFAULT_TRUSTED_HOSTS)

        # Validate CORS origins across all environments.
        for origin in self.cors_origins:
            _validate_origin_format(origin)
        if self.cors_allow_credentials and "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS cannot contain '*' when CORS_ALLOW_CREDENTIALS is True.")

        # Validate trusted hosts across all environments.
        for host in self.trusted_hosts:
            if "://" in host or "/" in host:
                raise ValueError(f"Invalid TRUSTED_HOSTS entry '{host}': expected hostname only.")

        # Strict production checks.
        if self.app_env == "production":
            if self.debug:
                raise ValueError("DEBUG must be False in production.")

            if self.secret_key is None:
                raise ValueError("SECRET_KEY is required in production.")
            _validate_secret_strength(self.secret_key.get_secret_value())

            if self.database_url is None or not self.database_url.get_secret_value().strip():
                raise ValueError("DATABASE_URL is required in production.")
            db_url_raw = self.database_url.get_secret_value().strip()
            if db_url_raw.startswith("sqlite"):
                raise ValueError("DATABASE_URL must not use SQLite in production.")
            if _DEV_PLACEHOLDER_DB_PASSWORD in db_url_raw:
                raise ValueError("DATABASE_URL must not use the development placeholder password in production.")

            if not self.cors_origins:
                raise ValueError("CORS_ORIGINS must be explicitly configured in production.")
            for origin in self.cors_origins:
                if origin == "*":
                    raise ValueError("Wildcard CORS origin '*' is not permitted in production.")
                parsed = urlparse(origin)
                if parsed.scheme != "https":
                    raise ValueError("All CORS_ORIGINS entries must use https:// in production.")
                if _is_local_host(parsed.netloc):
                    raise ValueError("Localhost CORS origins are not permitted in production.")

            if not self.trusted_hosts:
                raise ValueError("TRUSTED_HOSTS must be explicitly configured in production.")
            for host in self.trusted_hosts:
                if host == "*" or host.startswith("*."):
                    raise ValueError("Wildcard entries are not permitted in TRUSTED_HOSTS in production.")

        return self


settings = Settings()
