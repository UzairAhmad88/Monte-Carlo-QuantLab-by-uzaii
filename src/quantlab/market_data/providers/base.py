"""Provider-independent adapter contracts & deeply immutable DTOs (Step 2.2).

Aligns cleanly with **Stage 1 -> Stage 2** of the approved six-stage ADR-016
pipeline:
- Adapters acquire raw provider-native data and provenance metadata ONLY.
- Normalization (``ts_utc`` conversion, canonical ``OhlcvObservation`` creation)
  and data-quality validation (geometry checks, quarantine/rejection) remain
  strictly outside adapters (Step 2.5).
- Technical capability (``ProviderCapabilities``) is strictly separate from
  commercial entitlement (``LicenceStatus`` / ``AvailabilityStatus``, ADR-008).
- Classification invariants reuse the single authoritative public helper
  ``quantlab.schemas.validate_classification_invariants``.
- Nested provider payloads are recursively frozen with ``MappingProxyType`` and
  ``tuple`` and limited to strict JSON-compatible values (rejecting ``NaN``,
  ``Inf``, ``-Inf``, non-string keys, and arbitrary objects).
"""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import json
import math
from types import MappingProxyType
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from quantlab.market_data.providers.errors import (
    EntitlementRestrictedError,
    InvalidSourceMetadataError,
    MalformedResponseError,
)
from quantlab.schemas import (
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    LicenceStatus,
    TemporalClass,
    validate_classification_invariants,
)

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | Mapping[str, JsonValue] | tuple[JsonValue, ...]


def _validate_iana_tz(value: str) -> str:
    if not value or not value.strip():
        raise ValueError("Timezone must be a non-empty IANA timezone identifier.")
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Invalid IANA timezone: {value!r}") from exc
    return value


def _validate_utc_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware UTC.")
    if value.utcoffset() != timezone.utc.utcoffset(value):
        raise ValueError("Timestamp must be in UTC (offset +00:00).")
    return value


def freeze_json_value(value: Any, *, path: str = "$") -> JsonValue:
    """Recursively validate and freeze a strict JSON-compatible value.

    - ``dict`` / ``Mapping`` -> ``MappingProxyType`` (preserving key order).
    - ``list`` / ``tuple`` -> ``tuple``.
    - Allowed scalars: ``None``, ``bool``, ``int``, finite ``float``, ``str``.
    - Rejects ``float('nan')``, ``float('inf')``, ``float('-inf')``, non-string
      dict keys, ``bytes``, ``datetime``, and arbitrary Python objects with
      non-retryable ``MalformedResponseError``.
    - Preserves string values verbatim (including numeric strings like ``"NaN"``
      or ``"100.50"``) for later normalization and quality validation.
    """
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise MalformedResponseError(
                f"Non-finite float value {value!r} at {path} is not valid strict JSON."
            )
        return value
    if isinstance(value, Mapping):
        frozen: dict[str, JsonValue] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                raise MalformedResponseError(
                    f"Non-string mapping key {k!r} ({type(k).__name__}) at {path}."
                )
            frozen[k] = freeze_json_value(v, path=f"{path}.{k}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(
            freeze_json_value(item, path=f"{path}[{idx}]")
            for idx, item in enumerate(value)
        )
    raise MalformedResponseError(
        f"Unsupported non-JSON-serializable value of type {type(value).__name__} at {path}."
    )


def freeze_json_mapping(
    value: Any,
    *,
    field_name: str,
) -> Mapping[str, JsonValue]:
    """Validate and recursively freeze a top-level JSON mapping."""
    if not isinstance(value, Mapping):
        raise MalformedResponseError(
            f"{field_name} must be a mapping with string keys, got {type(value).__name__}."
        )
    result = freeze_json_value(value, path=field_name)
    assert isinstance(result, Mapping)
    return result


def to_json_compatible(value: Any) -> Any:
    """Convert frozen ``MappingProxyType``/``tuple`` trees into independent plain dicts/lists.

    Never mutates the original immutable acquisition objects. Raises
    non-retryable ``MalformedResponseError`` for unsupported or non-finite values.
    """
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise MalformedResponseError(
                f"Cannot serialize non-finite float value {value!r} to strict JSON."
            )
        return value
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                raise MalformedResponseError(
                    f"Cannot serialize non-string mapping key {k!r} ({type(k).__name__})."
                )
            out[k] = to_json_compatible(v)
        return out
    if isinstance(value, (list, tuple)):
        return [to_json_compatible(item) for item in value]
    raise MalformedResponseError(
        f"Cannot serialize unsupported type {type(value).__name__} to strict JSON."
    )


def serialize_canonical_json(value: Any) -> str:
    """Serialize a frozen JSON structure deterministically with ``allow_nan=False``.

    Uses sorted keys for canonical hashing and persistence — distinct from the
    original insertion order preserved inside ``RawBarRecord.payload``.
    """
    plain = to_json_compatible(value)
    try:
        return json.dumps(plain, sort_keys=True, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise MalformedResponseError(f"Canonical JSON serialization failed: {exc}") from exc


def resolve_explicit_metadata(
    *,
    field_name: str,
    declared_values: Sequence[tuple[str, str | None]],
) -> str | None:
    """Resolve metadata across precedence layers, rejecting all explicit conflicts.

    ``declared_values`` is ordered from highest to lowest precedence as
    ``(layer_name, value)`` pairs. No override bypass is permitted: if two
    explicit non-null declarations differ, always raises
    ``InvalidSourceMetadataError``. Missing values remain ``None`` (never
    defaulted silently to UTC or an inferred bar convention).
    """
    explicit = [(layer, val) for layer, val in declared_values if val is not None]
    if not explicit:
        return None
    distinct = {val for _, val in explicit}
    if len(distinct) > 1:
        detail_str = ", ".join(f"{layer}={val!r}" for layer, val in explicit)
        raise InvalidSourceMetadataError(
            f"Conflicting explicit {field_name} declarations: {detail_str}."
        )
    return explicit[0][1]


def check_production_entitlement(
    *,
    provider_code: str,
    licence_status: LicenceStatus,
    availability: AvailabilityStatus,
    data_origin: DataOrigin,
    temporal_class: TemporalClass,
    is_synthetic: bool,
) -> None:
    """Fail-closed allowlist gate for production entitlement (ADR-008).

    - Availability must be explicitly ``AvailabilityStatus.ENABLED``.
    - Classification invariants must hold via ``validate_classification_invariants``.
    - **Real data** (``is_synthetic=False``): allowed ONLY when
      ``licence_status is LicenceStatus.CLEARED``.
    - **Synthetic data** (``is_synthetic=True``): allowed ONLY when
      ``licence_status is LicenceStatus.NOT_REQUIRED`` (with
      ``data_origin=SYNTHETIC`` and ``temporal_class=NOT_APPLICABLE``).
    - Every other licence state (``PENDING``, ``INTERNAL_ONLY``, expired,
      revoked, unknown, or non-enum values) fails closed with
      non-retryable ``EntitlementRestrictedError``.
    """
    if availability is not AvailabilityStatus.ENABLED:
        avail_repr = availability.value if isinstance(availability, AvailabilityStatus) else repr(availability)
        raise EntitlementRestrictedError(
            f"Instrument/source availability {avail_repr!r} is not 'enabled'.",
            provider_code=provider_code,
        )

    try:
        validate_classification_invariants(data_origin, temporal_class, is_synthetic)
    except ValueError as exc:
        raise EntitlementRestrictedError(
            f"Invalid classification for production entitlement: {exc}",
            provider_code=provider_code,
        ) from exc

    if is_synthetic:
        if licence_status is not LicenceStatus.NOT_REQUIRED:
            lic_repr = licence_status.value if isinstance(licence_status, LicenceStatus) else repr(licence_status)
            raise EntitlementRestrictedError(
                f"Synthetic data requires licence_status='not_required', got {lic_repr!r}.",
                provider_code=provider_code,
            )
        return

    if licence_status is not LicenceStatus.CLEARED:
        lic_repr = licence_status.value if isinstance(licence_status, LicenceStatus) else repr(licence_status)
        raise EntitlementRestrictedError(
            f"Real data requires licence_status='cleared' for production use, got {lic_repr!r}.",
            provider_code=provider_code,
        )


class ProviderCapabilities(BaseModel):
    """Technical capabilities of a provider (separate from commercial entitlement)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    provider_code: str = Field(min_length=1, max_length=64)
    default_origin: DataOrigin
    licence_status: LicenceStatus
    supported_frequencies: frozenset[Frequency]
    supported_markets: frozenset[str] = frozenset()
    supports_historical_fetch: bool
    supports_file_upload: bool
    supports_volume: bool
    declares_no_volume: bool = False
    requires_auth: bool
    max_rows_per_request: int | None = Field(default=None, ge=1)
    requires_request_attestation: bool = False
    commercial_redistribution_permitted: bool = False


class SymbolMapping(BaseModel):
    """Explicit mapping between a canonical instrument and a provider symbol."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    instrument_id: UUID
    canonical_symbol: str = Field(min_length=1, max_length=32)
    provider_code: str = Field(min_length=1, max_length=64)
    provider_symbol: str = Field(min_length=1, max_length=64)
    declared_source_timezone: str | None = None
    bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED
    bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED

    @field_validator("declared_source_timezone")
    @classmethod
    def check_tz(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_iana_tz(value)

    @model_validator(mode="after")
    def check_convention(self) -> "SymbolMapping":
        if (
            self.bar_label_convention == BarLabelConvention.UNCONFIRMED
            and self.bar_convention_status != BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "bar_convention_status must be 'unconfirmed' when bar_label_convention is 'unconfirmed'."
            )
        if (
            self.bar_label_convention != BarLabelConvention.UNCONFIRMED
            and self.bar_convention_status == BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "bar_convention_status cannot be 'unconfirmed' when an explicit bar_label_convention is declared."
            )
        return self


class HistoricalOhlcvRequest(BaseModel):
    """Validated bounded request for pull-based historical OHLCV acquisition."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    mapping: SymbolMapping
    start_utc: datetime
    end_utc: datetime
    frequency: Frequency
    temporal_class: TemporalClass
    max_rows: int | None = Field(default=None, ge=1)
    timeout_seconds: float = Field(default=30.0, gt=0.0, le=300.0)

    @field_validator("start_utc", "end_utc")
    @classmethod
    def check_utc(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @model_validator(mode="after")
    def check_window(self) -> "HistoricalOhlcvRequest":
        if self.end_utc <= self.start_utc:
            raise ValueError("end_utc must be strictly greater than start_utc.")
        return self


class RawBarRecord(BaseModel):
    """Deeply immutable acquired raw bar record (pre-normalization, ADR-016 Stage 2)."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    source_row_number: int = Field(ge=1)
    source_timestamp: str = Field(min_length=1)
    payload: MappingProxyType[str, Any]

    @field_validator("payload", mode="before")
    @classmethod
    def freeze_payload(cls, value: Any) -> Mapping[str, JsonValue]:
        return freeze_json_mapping(value, field_name="payload")


class HistoricalOhlcvAcquisitionResult(BaseModel):
    """Deeply immutable acquisition result carrying raw bars and provenance metadata.

    Preserves verbatim ``source_timestamp``, incoming ``source_row_number``
    order, and recursively frozen provider payloads. Does NOT compute ``ts_utc``,
    sort rows, repair financial values, or grant commercial entitlements.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    provider_code: str = Field(min_length=1, max_length=64)
    mapping: SymbolMapping
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    frequency: Frequency
    retrieved_at: datetime
    source_timezone: str | None = None
    bar_label_convention: BarLabelConvention
    bar_convention_status: BarConventionStatus
    declares_no_volume: bool = False
    raw_bars: tuple[RawBarRecord, ...] = ()
    source_metadata: MappingProxyType[str, Any] = Field(default_factory=lambda: MappingProxyType({}))
    capability_notes: tuple[str, ...] = ()

    @field_validator("retrieved_at")
    @classmethod
    def check_retrieved_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @field_validator("source_timezone")
    @classmethod
    def check_source_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_iana_tz(value)

    @field_validator("source_metadata", mode="before")
    @classmethod
    def freeze_source_metadata(cls, value: Any) -> Mapping[str, JsonValue]:
        if value is None:
            return MappingProxyType({})
        return freeze_json_mapping(value, field_name="source_metadata")

    @model_validator(mode="after")
    def check_invariants(self) -> "HistoricalOhlcvAcquisitionResult":
        validate_classification_invariants(
            self.data_origin, self.temporal_class, self.is_synthetic
        )
        if (
            self.bar_label_convention == BarLabelConvention.UNCONFIRMED
            and self.bar_convention_status != BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "bar_convention_status must be 'unconfirmed' when bar_label_convention is 'unconfirmed'."
            )
        if (
            self.bar_label_convention != BarLabelConvention.UNCONFIRMED
            and self.bar_convention_status == BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "bar_convention_status cannot be 'unconfirmed' when an explicit bar_label_convention is declared."
            )
        return self


class BaseDataProvider(ABC):
    """Minimal shared provider contract for identity and capability discovery.

    CSV upload (Step 2.3), synthetic generation (Step 2.4), and pull-based
    historical APIs all implement ``BaseDataProvider`` without being forced to
    expose irrelevant remote fetch methods.
    """

    @property
    @abstractmethod
    def provider_code(self) -> str:
        """Stable unique provider identifier."""
        raise NotImplementedError

    @property
    @abstractmethod
    def default_origin(self) -> DataOrigin:
        """Default orthogonal ``DataOrigin`` for this provider."""
        raise NotImplementedError

    @property
    @abstractmethod
    def licence_status(self) -> LicenceStatus:
        """Commercial licensing verification status (ADR-008)."""
        raise NotImplementedError

    @abstractmethod
    def describe_capabilities(self) -> ProviderCapabilities:
        """Return technical capabilities (independent of commercial entitlement)."""
        raise NotImplementedError


class HistoricalBarFetcher(BaseDataProvider, ABC):
    """Optional interface for pull-based historical OHLCV market-data providers."""

    @abstractmethod
    def fetch_historical_ohlcv(
        self, request: HistoricalOhlcvRequest
    ) -> HistoricalOhlcvAcquisitionResult:
        """Acquire raw historical OHLCV observations without normalizing or persisting."""
        raise NotImplementedError
