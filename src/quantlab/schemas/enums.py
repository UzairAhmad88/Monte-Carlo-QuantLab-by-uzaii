"""Pure domain enumerations for Monte Carlo QuantLab canonical schemas.

Zero infrastructure dependencies (ADR-007 / ADR-014 ``schemas_is_leaf``).
Vocabulary aligns strictly with ``docs/phase-2/PHASE_2_DATA_MODEL_SPECIFICATION.md``.
"""

from enum import Enum


class DataOrigin(str, Enum):
    """Where a dataset originated (orthogonal to timeliness and synthetic flag)."""

    USER_CSV = "user_csv"
    SYNTHETIC = "synthetic"
    PROVIDER_API = "provider_api"
    LICENSED_VENDOR = "licensed_vendor"


class TemporalClass(str, Enum):
    """Timeliness classification of a dataset."""

    HISTORICAL = "historical"
    DELAYED = "delayed"
    LIVE = "live"
    NOT_APPLICABLE = "not_applicable"


class AvailabilityStatus(str, Enum):
    """Instrument / dataset availability status (ADR-006 / ADR-008)."""

    ENABLED = "enabled"
    PENDING_LICENCE = "pending_licence"
    DISABLED = "disabled"


class LicenceStatus(str, Enum):
    """Commercial licensing verification state for a data provider (ADR-008)."""

    INTERNAL_ONLY = "internal_only"
    PENDING = "pending"
    CLEARED = "cleared"
    NOT_REQUIRED = "not_required"


class BarLabelConvention(str, Enum):
    """Semantic timestamp label convention for aggregated OHLC bars."""

    OPEN = "open"
    CLOSE = "close"
    UNCONFIRMED = "unconfirmed"


class BarConventionStatus(str, Enum):
    """Confirmation state for a dataset's bar-label convention."""

    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"


class AdjustmentMethod(str, Enum):
    """Price corporate-action adjustment basis."""

    RAW = "raw"
    SPLIT_ADJUSTED = "split_adjusted"
    TOTAL_RETURN = "total_return"


class Frequency(str, Enum):
    """Canonical bar frequency (v1 supports daily ``1d``)."""

    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    H1 = "1h"
    D1 = "1d"
    W1 = "1w"
    MO1 = "1mo"


class VolumeStatus(str, Enum):
    """Provenance status distinguishing legitimate null/zero volume."""

    PRESENT = "present"
    ZERO = "zero"
    DECLARED_NULL = "declared_null"
    MISSING_UPSTREAM = "missing_upstream"


class ImportJobStatus(str, Enum):
    """Controlled-mutable lifecycle states for ``DataImportJob`` (ADR-018)."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    QUARANTINED = "quarantined"
    FAILED = "failed"


class ValidationOutcome(str, Enum):
    """Summary outcome recorded in an append-only ``ValidationResult``."""

    VALID = "valid"
    QUARANTINED = "quarantined"
    REJECTED = "rejected"


class QualitySeverity(str, Enum):
    """Severity tier for individual ``DataQualityIssue`` records."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFORMATIONAL = "INFORMATIONAL"
