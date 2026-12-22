"""Typed, secret-free error hierarchy for market-data providers (Step 2.2).

All upstream provider failures must be mapped into one of these explicit
subclasses with a stable ``error_code`` and explicit ``retryable`` boolean.
Retries are strictly caller-orchestrated and bounded; adapters must never
perform hidden infinite retry loops or silently fall back to synthetic data
or another provider.
"""

from collections.abc import Mapping
import math
from typing import Any

_SENSITIVE_KEY_FRAGMENTS = (
    "api_key",
    "apikey",
    "authorization",
    "bearer",
    "cookie",
    "credential",
    "password",
    "secret",
    "token",
)


def _sanitize_details(details: Mapping[str, Any] | None) -> dict[str, object]:
    """Redact any detail entries whose key suggests secret/credential material."""
    if not details:
        return {}
    sanitized: dict[str, object] = {}
    for key, value in details.items():
        key_str = str(key)
        lowered = key_str.lower()
        if any(fragment in lowered for fragment in _SENSITIVE_KEY_FRAGMENTS):
            sanitized[key_str] = "[REDACTED]"
        else:
            sanitized[key_str] = value
    return sanitized


class ProviderError(Exception):
    """Base class for all typed market-data provider errors."""

    error_code: str = "PROVIDER_ERROR"
    retryable: bool = False

    def __init__(
        self,
        message: str,
        *,
        provider_code: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.provider_code = provider_code
        self.details: dict[str, object] = _sanitize_details(details)
        prefix = f"[{self.error_code}]"
        if provider_code:
            prefix = f"[{self.error_code}:{provider_code}]"
        super().__init__(f"{prefix} {message}")


class AuthenticationError(ProviderError):
    """Invalid, missing, or expired provider credentials (non-retryable)."""

    error_code = "AUTH_FAILED"
    retryable = False


class EntitlementRestrictedError(ProviderError):
    """Provider is unlicensed, internal-only, or lacks account entitlement (ADR-008)."""

    error_code = "ENTITLEMENT_RESTRICTED"
    retryable = False


class UnsupportedInstrumentError(ProviderError):
    """Canonical instrument is unmapped or unavailable on the provider."""

    error_code = "UNSUPPORTED_INSTRUMENT"
    retryable = False


class UnsupportedFrequencyError(ProviderError):
    """Requested frequency is not supported by the provider."""

    error_code = "UNSUPPORTED_FREQUENCY"
    retryable = False


class InvalidSourceMetadataError(ProviderError):
    """Missing, invalid, or conflicting explicit source metadata (timezone/convention)."""

    error_code = "INVALID_SOURCE_METADATA"
    retryable = False


class MalformedResponseError(ProviderError):
    """Unparseable response envelope, unsupported value, or unrepresentable record."""

    error_code = "MALFORMED_RESPONSE"
    retryable = False


class DataUnavailableError(ProviderError):
    """Provider explicitly confirmed no observations exist for a valid request.

    Must NOT be used for outages or ambiguous failures (use
    ``ProviderUnavailableError`` for transient or unknown upstream failures).
    """

    error_code = "DATA_UNAVAILABLE"
    retryable = False


class RateLimitError(ProviderError):
    """Upstream rate limit or quota reached (retryable with bounded backoff)."""

    error_code = "RATE_LIMITED"
    retryable = True

    def __init__(
        self,
        message: str,
        *,
        provider_code: str | None = None,
        retry_after_seconds: float | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        if retry_after_seconds is not None:
            if isinstance(retry_after_seconds, bool) or not isinstance(
                retry_after_seconds, (int, float)
            ):
                raise ValueError("retry_after_seconds must be a finite non-negative number.")
            if not math.isfinite(retry_after_seconds) or retry_after_seconds < 0:
                raise ValueError("retry_after_seconds must be a finite non-negative number.")
            self.retry_after_seconds: float | None = float(retry_after_seconds)
        else:
            self.retry_after_seconds = None
        super().__init__(message, provider_code=provider_code, details=details)


class NetworkTimeoutError(ProviderError):
    """Upstream connect or read timeout (retryable with bounded backoff)."""

    error_code = "NETWORK_TIMEOUT"
    retryable = True


class ProviderUnavailableError(ProviderError):
    """Temporary upstream outage or HTTP 5xx failure (retryable with bounded backoff)."""

    error_code = "PROVIDER_UNAVAILABLE"
    retryable = True
