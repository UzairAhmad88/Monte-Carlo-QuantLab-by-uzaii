"""Canonical Phase 2 market-data, provenance, FX, and validation schemas.

Pure Pydantic v2 domain models — leaf package with zero infrastructure imports
(ADR-007 / ADR-014 ``schemas_is_leaf``).

Important architectural boundaries:
- **ADR-003 compatibility (Option a):** Persist only the three orthogonal
  attributes ``data_origin``, ``temporal_class``, and ``is_synthetic``. No
  redundant persisted ``data_kind`` field is defined.
- **OHLCV bar-geometry boundary (ADR-016):** ``OhlcvObservation`` validates
  structural types, required fields, finiteness, positive prices, and
  nullable-volume provenance ONLY. Questionable bar geometry (e.g.,
  ``high < low``, ``high < max(open, close)``, ``low > min(open, close)``)
  remains representable here so Step 2.5 data-quality validation can detect,
  record, and quarantine/reject it without silent repair.
- **Immutability (ADR-018):** ``Dataset``, ``OhlcvObservation``,
  ``DataQualityIssue``, ``ProvenanceRecord``, and ``ValidationResult`` use
  ``ConfigDict(frozen=True)``. ``DataImportJob`` is controlled-mutable.
- **Licensing (ADR-008):** Rights-attestation fields record a user's assertion
  of rights; they do NOT grant or prove a commercial redistribution licence.
"""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from quantlab.schemas.enums import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    ImportJobStatus,
    LicenceStatus,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    VolumeStatus,
)
from quantlab.schemas.instruments import (
    _validate_currency_code,
    _validate_iana_timezone,
    _validate_optional_iana_timezone,
)

_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _to_decimal(value: object, *, field_name: str) -> Decimal:
    if isinstance(value, bool | complex):
        raise ValueError(f"{field_name} must be a real finite numeric value.")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"{field_name} must not be empty.")
        try:
            return Decimal(stripped)
        except InvalidOperation as exc:
            raise ValueError(f"{field_name} is not a valid decimal: {value!r}") from exc
    raise ValueError(f"{field_name} must be a real finite numeric value.")


def _validate_positive_finite(value: Decimal, *, field_name: str) -> Decimal:
    if not value.is_finite():
        raise ValueError(f"{field_name} must be finite.")
    if value <= Decimal("0"):
        raise ValueError(f"{field_name} must be strictly positive (> 0).")
    return value


def _validate_non_negative_finite(value: Decimal, *, field_name: str) -> Decimal:
    if not value.is_finite():
        raise ValueError(f"{field_name} must be finite.")
    if value < Decimal("0"):
        raise ValueError(f"{field_name} must be non-negative (>= 0).")
    return value


def _validate_sha256(value: str) -> str:
    if not _SHA256_RE.fullmatch(value):
        raise ValueError("Must be a 64-character hexadecimal SHA-256 digest.")
    return value.lower()


def _validate_utc_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware UTC.")
    if value.utcoffset() != timezone.utc.utcoffset(value):
        raise ValueError("Timestamp must be in UTC (offset +00:00).")
    return value


def validate_classification_invariants(
    data_origin: DataOrigin,
    temporal_class: TemporalClass,
    is_synthetic: bool,
) -> None:
    """Enforce orthogonal ADR-003 classification invariants and runtime types."""
    if not isinstance(data_origin, DataOrigin):
        raise ValueError(
            f"data_origin must be a valid DataOrigin enum value, got {data_origin!r} "
            f"({type(data_origin).__name__})."
        )
    if not isinstance(temporal_class, TemporalClass):
        raise ValueError(
            f"temporal_class must be a valid TemporalClass enum value, got {temporal_class!r} "
            f"({type(temporal_class).__name__})."
        )
    if not isinstance(is_synthetic, bool):
        raise ValueError(
            f"is_synthetic must be a bool, got {is_synthetic!r} "
            f"({type(is_synthetic).__name__})."
        )

    if data_origin == DataOrigin.SYNTHETIC:
        if not is_synthetic:
            raise ValueError(
                "data_origin='synthetic' requires is_synthetic=True (ADR-003)."
            )
        if temporal_class != TemporalClass.NOT_APPLICABLE:
            raise ValueError(
                "data_origin='synthetic' requires temporal_class='not_applicable'."
            )
        return

    if is_synthetic:
        raise ValueError(
            f"Non-synthetic data_origin={data_origin.value!r} cannot have is_synthetic=True (ADR-003)."
        )
    if temporal_class == TemporalClass.NOT_APPLICABLE:
        raise ValueError(
            f"Non-synthetic data_origin={data_origin.value!r} requires an explicit applicable "
            "temporal_class ('historical', 'delayed', or 'live')."
        )


_LEGACY_TEMPORAL_MAP: dict[str, TemporalClass] = {
    "historical": TemporalClass.HISTORICAL,
    "delayed": TemporalClass.DELAYED,
    "live": TemporalClass.LIVE,
}


def resolve_legacy_data_kind(
    data_kind: str,
    *,
    data_origin: DataOrigin | None = None,
    temporal_class: TemporalClass | None = None,
) -> tuple[DataOrigin, TemporalClass, bool]:
    """Resolve legacy ADR-003 ``data_kind`` into orthogonal Phase 2 attributes.

    Exact compatibility rules (never invents origin or timeliness):
    - ``"synthetic"``: only ``SYNTHETIC``, ``NOT_APPLICABLE``, ``True``.
    - ``"user_supplied"``: only ``USER_CSV`` with an explicitly supplied
      applicable ``temporal_class`` (``historical``, ``delayed``, or ``live``),
      and ``is_synthetic=False``.
    - ``"historical"`` / ``"delayed"`` / ``"live"``: requires an explicitly
      supplied non-synthetic ``data_origin`` and matching ``temporal_class``.
    """
    normalized = data_kind.strip().lower()
    if normalized == "synthetic":
        if data_origin is not None and data_origin != DataOrigin.SYNTHETIC:
            raise ValueError(
                f"Legacy data_kind='synthetic' conflicts with data_origin={data_origin.value!r}."
            )
        if temporal_class is not None and temporal_class != TemporalClass.NOT_APPLICABLE:
            raise ValueError(
                f"Legacy data_kind='synthetic' conflicts with temporal_class={temporal_class.value!r}."
            )
        return (DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, True)

    if normalized == "user_supplied":
        if data_origin is None or temporal_class is None:
            raise ValueError(
                "Ambiguous legacy data_kind='user_supplied' cannot be mapped without explicit "
                "data_origin and temporal_class."
            )
        if data_origin != DataOrigin.USER_CSV:
            raise ValueError(
                f"Legacy data_kind='user_supplied' requires data_origin='user_csv', "
                f"got {data_origin.value!r}."
            )
        validate_classification_invariants(data_origin, temporal_class, is_synthetic=False)
        return (data_origin, temporal_class, False)

    if normalized in _LEGACY_TEMPORAL_MAP:
        expected_temporal = _LEGACY_TEMPORAL_MAP[normalized]
        if data_origin is None:
            raise ValueError(
                f"Ambiguous legacy data_kind={data_kind!r} cannot be mapped without explicit "
                "data_origin."
            )
        if temporal_class is None:
            raise ValueError(
                f"Ambiguous legacy data_kind={data_kind!r} cannot be mapped without explicit "
                "temporal_class."
            )
        if data_origin == DataOrigin.SYNTHETIC:
            raise ValueError(
                f"Legacy data_kind={data_kind!r} conflicts with data_origin='synthetic'."
            )
        if temporal_class != expected_temporal:
            raise ValueError(
                f"Legacy data_kind={data_kind!r} requires temporal_class={expected_temporal.value!r}, "
                f"got {temporal_class.value!r}."
            )
        validate_classification_invariants(data_origin, temporal_class, is_synthetic=False)
        return (data_origin, temporal_class, False)

    raise ValueError(f"Unknown legacy data_kind: {data_kind!r}")


class DataProvider(BaseModel):
    """Market-data source provider definition (ADR-008)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1)
    default_origin: DataOrigin
    licence_status: LicenceStatus
    requires_auth: bool
    rate_limit_spec: dict[str, Any] | None = None


class DataSource(BaseModel):
    """Provider-specific feed and symbol mapping for an ``Instrument``."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    provider_id: UUID
    instrument_id: UUID
    provider_symbol: str = Field(min_length=1, max_length=64)
    source_timezone: str
    bar_label_convention: BarLabelConvention
    bar_convention_status: BarConventionStatus

    @field_validator("source_timezone")
    @classmethod
    def check_source_timezone(cls, value: str) -> str:
        return _validate_iana_timezone(value)

    @model_validator(mode="after")
    def check_convention_consistency(self) -> "DataSource":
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


class Dataset(BaseModel):
    """Immutable provenance-tracked dataset version (ADR-018)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    parent_dataset_id: UUID | None = None
    version_number: int = Field(ge=1)
    instrument_id: UUID
    provider_id: UUID
    source_dataset_id: str | None = None
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    frequency: Frequency
    adjustment_method: AdjustmentMethod
    quote_currency: str
    effective_source_timezone: str
    effective_calendar_id: str = Field(min_length=1)
    effective_bar_label_convention: BarLabelConvention
    effective_bar_convention_status: BarConventionStatus
    content_hash: str
    retrieved_at: datetime

    @field_validator("quote_currency")
    @classmethod
    def check_quote_currency(cls, value: str) -> str:
        return _validate_currency_code(value)

    @field_validator("effective_source_timezone")
    @classmethod
    def check_effective_timezone(cls, value: str) -> str:
        return _validate_iana_timezone(value)

    @field_validator("content_hash")
    @classmethod
    def check_content_hash(cls, value: str) -> str:
        return _validate_sha256(value)

    @field_validator("retrieved_at")
    @classmethod
    def check_retrieved_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @model_validator(mode="after")
    def check_invariants(self) -> "Dataset":
        validate_classification_invariants(
            self.data_origin, self.temporal_class, self.is_synthetic
        )
        if (
            self.effective_bar_label_convention == BarLabelConvention.UNCONFIRMED
            and self.effective_bar_convention_status != BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "effective_bar_convention_status must be 'unconfirmed' when "
                "effective_bar_label_convention is 'unconfirmed'."
            )
        if (
            self.effective_bar_label_convention != BarLabelConvention.UNCONFIRMED
            and self.effective_bar_convention_status == BarConventionStatus.UNCONFIRMED
        ):
            raise ValueError(
                "effective_bar_convention_status cannot be 'unconfirmed' when "
                "effective_bar_label_convention is explicitly declared."
            )
        return self

    @property
    def legacy_data_kind(self) -> str | None:
        """Read-only ADR-003 compatibility label (not persisted/serialized).

        Returns ``"synthetic"`` iff ``is_synthetic=True``; otherwise ``None`` so
        non-synthetic datasets are never misrepresented as a single legacy tag.
        """
        return "synthetic" if self.is_synthetic else None


class OhlcvObservation(BaseModel):
    """Immutable canonical OHLCV bar record (ADR-018).

    Intentionally does **not** enforce OHLC bar geometry (``high >= low``,
    ``high >= max(open, close)``, ``low <= min(open, close)``). Those checks
    belong to Step 2.5 data-quality validation (ADR-016 Stage 4) so questionable
    source observations remain representable for diagnostics and quarantine.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    dataset_id: UUID
    source_row_number: int = Field(ge=1)
    ts_utc: datetime | None = None
    session_date: date | None = None
    source_timestamp: str = Field(min_length=1)
    source_tz: str | None = None
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None
    volume_status: VolumeStatus
    revision_of: UUID | None = None

    @field_validator("ts_utc")
    @classmethod
    def check_ts_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return _validate_utc_aware(value)

    @field_validator("source_tz")
    @classmethod
    def check_source_tz(cls, value: str | None) -> str | None:
        return _validate_optional_iana_timezone(value)

    @field_validator("open", "high", "low", "close", mode="before")
    @classmethod
    def parse_price(cls, value: object, info: Any) -> Decimal:
        return _to_decimal(value, field_name=str(info.field_name))

    @field_validator("open", "high", "low", "close")
    @classmethod
    def check_price(cls, value: Decimal, info: Any) -> Decimal:
        return _validate_positive_finite(value, field_name=str(info.field_name))

    @field_validator("volume", mode="before")
    @classmethod
    def parse_volume(cls, value: object) -> Decimal | None:
        if value is None:
            return None
        return _to_decimal(value, field_name="volume")

    @field_validator("volume")
    @classmethod
    def check_volume(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return _validate_non_negative_finite(value, field_name="volume")

    @model_validator(mode="after")
    def check_volume_status_consistency(self) -> "OhlcvObservation":
        if self.volume is None:
            if self.volume_status not in (
                VolumeStatus.DECLARED_NULL,
                VolumeStatus.MISSING_UPSTREAM,
            ):
                raise ValueError(
                    f"volume=None requires volume_status in ('declared_null', 'missing_upstream'), "
                    f"got {self.volume_status.value!r}."
                )
        elif self.volume == Decimal("0"):
            if self.volume_status != VolumeStatus.ZERO:
                raise ValueError(
                    f"volume=0 requires volume_status='zero', got {self.volume_status.value!r}."
                )
        else:
            if self.volume_status != VolumeStatus.PRESENT:
                raise ValueError(
                    f"volume>0 requires volume_status='present', got {self.volume_status.value!r}."
                )
        return self


class HistoricalTimeSeries(BaseModel):
    """Read-only derived logical DTO pairing a dataset with its bars.

    **Eligibility contract (important limitation):**
    This DTO is a *transport/representation* model only — it is **NOT** an
    authoritative eligibility or licensing decision. ``current_data_status ==
    VALID`` alone does **not** prove commercial or analytical eligibility.
    The validator below enforces only the minimal structural guard that
    ``analytical_eligible=True`` cannot coexist with a non-``VALID`` or missing
    ``current_data_status``.

    The future authoritative service-layer gate (Step 2.7
    ``DatasetService.require_analytical_eligible(dataset_id)``) MUST verify all
    five conditions before exposing data to analytics:
    1. The latest applicable append-only ``ValidationResult`` is ``valid``.
    2. The dataset's bar-label convention is ``confirmed``.
    3. Source entitlement/licensing permits analytical use (ADR-008).
    4. Dataset and source status permit use.
    5. Quarantined and rejected observations cannot enter analytical results.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    dataset_id: UUID
    instrument_id: UUID
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    current_data_status: ValidationOutcome | None = None
    analytical_eligible: bool = False
    bars: tuple[OhlcvObservation, ...] = ()

    @model_validator(mode="after")
    def check_invariants(self) -> "HistoricalTimeSeries":
        validate_classification_invariants(
            self.data_origin, self.temporal_class, self.is_synthetic
        )
        if self.analytical_eligible and self.current_data_status != ValidationOutcome.VALID:
            raise ValueError(
                "analytical_eligible=True requires current_data_status='valid'."
            )
        return self

    @property
    def legacy_data_kind(self) -> str | None:
        """Read-only ADR-003 compatibility label (not persisted/serialized)."""
        return "synthetic" if self.is_synthetic else None


class CurrencyPair(BaseModel):
    """FX conversion pair where ``rate = quote_currency / base_currency`` (ADR-004)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    base_currency: str
    quote_currency: str

    @field_validator("base_currency", "quote_currency")
    @classmethod
    def check_currency(cls, value: str) -> str:
        return _validate_currency_code(value)

    @model_validator(mode="after")
    def check_distinct_currencies(self) -> "CurrencyPair":
        if self.base_currency == self.quote_currency:
            raise ValueError(
                f"base_currency and quote_currency must differ (got {self.base_currency!r})."
            )
        return self


class FxRate(BaseModel):
    """Dated, provenance-tagged FX rate observation (``rate = quote / base``).

    ``max_staleness_hours`` is intentionally absent: staleness is a query-time
    policy parameter, not an intrinsic attribute of a historical rate.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    dataset_id: UUID
    currency_pair_id: UUID
    ts_utc: datetime
    source_timestamp: str = Field(min_length=1)
    source_tz: str | None = None
    rate: Decimal
    is_inverted: bool = False

    @field_validator("ts_utc")
    @classmethod
    def check_ts_utc(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @field_validator("source_tz")
    @classmethod
    def check_source_tz(cls, value: str | None) -> str | None:
        return _validate_optional_iana_timezone(value)

    @field_validator("rate", mode="before")
    @classmethod
    def parse_rate(cls, value: object) -> Decimal:
        return _to_decimal(value, field_name="rate")

    @field_validator("rate")
    @classmethod
    def check_rate(cls, value: Decimal) -> Decimal:
        return _validate_positive_finite(value, field_name="rate")


class DataImportJob(BaseModel):
    """Controlled-mutable ingestion job tracking record (ADR-018)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID | None = None
    provider_id: UUID
    status: ImportJobStatus
    file_name: str | None = None
    file_hash: str | None = None
    rows_received: int = Field(ge=0)
    rows_accepted: int = Field(ge=0)
    rows_rejected: int = Field(ge=0)
    idempotency_key: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    @field_validator("file_hash")
    @classmethod
    def check_file_hash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_sha256(value)

    @field_validator("created_at")
    @classmethod
    def check_created_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @field_validator("completed_at")
    @classmethod
    def check_completed_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return _validate_utc_aware(value)

    @model_validator(mode="after")
    def check_timestamps(self) -> "DataImportJob":
        if self.completed_at is not None and self.completed_at < self.created_at:
            raise ValueError("completed_at cannot be earlier than created_at.")
        return self


class ValidationResult(BaseModel):
    """Append-only validation summary outcome for a ``Dataset`` (ADR-018)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    dataset_id: UUID
    validator_version: str = Field(min_length=1)
    outcome: ValidationOutcome
    critical_count: int = Field(ge=0)
    high_count: int = Field(ge=0)
    medium_count: int = Field(ge=0)
    low_count: int = Field(ge=0)
    checked_at: datetime

    @field_validator("checked_at")
    @classmethod
    def check_checked_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)


class DataQualityIssue(BaseModel):
    """Immutable individual validation finding tied to a ``ValidationResult`` (ADR-018)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    validation_result_id: UUID
    severity: QualitySeverity
    rule_code: str = Field(min_length=1)
    row_number: int | None = Field(default=None, ge=1)
    field_name: str | None = None
    message: str = Field(min_length=1)
    raw_value: str | None = None


class ProvenanceRecord(BaseModel):
    """Immutable lineage and user rights-attestation record (ADR-008 / ADR-018).

    ``rights_attestation_*`` fields document a user's assertion of internal-use
    rights ONLY — they are **not** proof of a commercial redistribution licence.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    dataset_id: UUID
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    provider_id: UUID
    source_reference: str = Field(min_length=1)
    licence_id: str | None = None
    rights_attested_at: datetime | None = None
    rights_attestation_scope: str | None = None
    rights_attestation_actor: str | None = None
    rights_attestation_note: str | None = None
    content_hash: str
    created_at: datetime

    @field_validator("content_hash")
    @classmethod
    def check_content_hash(cls, value: str) -> str:
        return _validate_sha256(value)

    @field_validator("rights_attested_at")
    @classmethod
    def check_rights_attested_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return _validate_utc_aware(value)

    @field_validator("created_at")
    @classmethod
    def check_created_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @model_validator(mode="after")
    def check_invariants(self) -> "ProvenanceRecord":
        validate_classification_invariants(
            self.data_origin, self.temporal_class, self.is_synthetic
        )
        return self

    @property
    def legacy_data_kind(self) -> str | None:
        """Read-only ADR-003 compatibility label (not persisted/serialized)."""
        return "synthetic" if self.is_synthetic else None
