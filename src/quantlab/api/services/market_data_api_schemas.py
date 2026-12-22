"""Pydantic v2 API request, response, and error DTOs for Phase 2 Step 2.7."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from quantlab.api.services.cursor import OrderByField, SortDirection
from quantlab.schemas import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    ImportJobStatus,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    VolumeStatus,
)

RetrievalMode = Literal["eligible", "validated", "raw"]


class ApiErrorResponse(BaseModel):
    """Consistent, safe error payload (never leaks stack traces or DB secrets)."""

    model_config = ConfigDict(extra="forbid")

    error_code: str
    message: str
    detail: dict[str, Any] | None = None


class CsvColumnMappingPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: str = Field(min_length=1)
    open: str = Field(min_length=1)
    high: str = Field(min_length=1)
    low: str = Field(min_length=1)
    close: str = Field(min_length=1)
    volume: str | None = None


class CsvRightsAttestationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: str = Field(min_length=1)
    actor: str = Field(min_length=1)
    note: str | None = None
    attested_at: datetime | None = None


class CsvImportRequest(BaseModel):
    """JSON CSV import request (multipart deferred until ``python-multipart`` approved)."""

    model_config = ConfigDict(extra="forbid")

    instrument: str = Field(min_length=1, description="Registry symbol or UUID (ADR-006).")
    file_name: str = Field(default="upload.csv", min_length=1, max_length=256)
    csv_content: str = Field(min_length=1, description="Raw UTF-8 CSV payload.")
    temporal_class: TemporalClass
    frequency: Frequency = Frequency.D1
    adjustment_method: AdjustmentMethod = AdjustmentMethod.RAW
    source_timezone: str | None = None
    calendar_id: str | None = None
    bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED
    bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED
    column_mapping: CsvColumnMappingPayload
    rights_attestation: CsvRightsAttestationPayload
    parent_dataset_id: UUID | None = None
    version_number: int = Field(default=1, ge=1)


class SyntheticDatasetApiRequest(BaseModel):
    """Validated synthetic dataset generation request (Step 2.4 contract)."""

    model_config = ConfigDict(extra="forbid")

    instrument: str = Field(min_length=1, description="Registry symbol or UUID (ADR-006).")
    starting_price: float = Field(gt=0)
    mu_annual: float
    sigma_annual: float = Field(ge=0)
    periods_per_year: float = Field(gt=0)
    n_bars: int = Field(ge=1, le=100_000)
    frequency: Frequency = Frequency.D1
    seed: int = Field(description="Explicit integer random seed for reproducibility.")
    start_ts_utc: datetime
    wick_vol_ratio: float = Field(default=0.25, ge=0.0, le=2.0)


class ImportDatasetResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    already_existed: bool
    job_status: ImportJobStatus
    dataset_id: UUID | None = None
    instrument_symbol: str
    data_origin: DataOrigin | None = None
    temporal_class: TemporalClass | None = None
    is_synthetic: bool | None = None
    synthetic_notice: str | None = None
    validation_result_id: UUID | None = None
    validation_outcome: ValidationOutcome | None = None
    observations_persisted: int = 0
    accepted_count: int = 0
    warning_count: int = 0
    quarantined_count: int = 0
    rejected_count: int = 0
    issues_truncated: bool = False
    total_issue_count: int = 0
    analytical_eligible: bool = False


class DatasetSummaryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    parent_dataset_id: UUID | None = None
    version_number: int
    instrument_id: UUID
    provider_id: UUID
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    synthetic_notice: str | None = None
    frequency: Frequency
    adjustment_method: AdjustmentMethod
    quote_currency: str
    effective_source_timezone: str
    effective_calendar_id: str
    effective_bar_label_convention: BarLabelConvention
    effective_bar_convention_status: BarConventionStatus
    content_hash: str
    retrieved_at: datetime
    current_data_status: ValidationOutcome | None = None
    analytical_eligible: bool = False


class ProvenanceDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID
    data_origin: DataOrigin
    temporal_class: TemporalClass
    is_synthetic: bool
    provider_id: UUID
    source_reference: str
    licence_id: str | None = None
    rights_attested_at: datetime | None = None
    rights_attestation_scope: str | None = None
    rights_attestation_actor: str | None = None
    content_hash: str
    created_at: datetime


class QualityIssueDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    validation_result_id: UUID
    severity: QualitySeverity
    rule_code: str
    row_number: int | None = None
    field_name: str | None = None
    message: str
    raw_value: str | None = None


class QualityReportDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    validation_result_id: UUID | None = None
    validator_version: str | None = None
    normalization_version: str | None = None
    outcome: ValidationOutcome | None = None
    checked_at: datetime | None = None
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    informational_count: int = 0
    total_issue_count: int = 0
    issues_truncated: bool = False
    accepted_count: int = 0
    warning_count: int = 0
    quarantined_count: int = 0
    rejected_count: int = 0
    effective_bar_convention_status: BarConventionStatus | None = None
    analytical_eligible: bool = False
    eligibility_reasons: tuple[str, ...] = ()
    issues: tuple[QualityIssueDTO, ...] = ()


class DatasetDetailDTO(DatasetSummaryDTO):
    provenance: ProvenanceDTO | None = None
    eligibility_reasons: tuple[str, ...] = ()


class DatasetPageDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[DatasetSummaryDTO]
    next_cursor: str | None = None
    limit: int


class ObservationDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID
    source_row_number: int
    ts_utc: datetime | None = None
    session_date: date | None = None
    source_timestamp: str
    source_tz: str | None = None
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None
    volume_status: VolumeStatus
    disposition: str
    issue_codes: list[str]
    revision_of: UUID | None = None


class ObservationPageDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    mode: RetrievalMode
    order_by: OrderByField
    direction: SortDirection
    is_synthetic: bool
    synthetic_notice: str | None = None
    analytical_eligible: bool
    items: list[ObservationDTO]
    next_cursor: str | None = None
    limit: int


class ImportJobDTO(BaseModel):
    """Controlled-mutable DataImportJob status & lifecycle view (ADR-018)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID | None = None
    provider_id: UUID
    status: ImportJobStatus
    file_name: str | None = None
    file_hash: str | None = None
    rows_received: int
    rows_accepted: int
    rows_rejected: int
    idempotency_key: str | None = None
    retry_count: int
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ImportJobPageDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ImportJobDTO]
    limit: int


class ValidationHistoryItemDTO(BaseModel):
    """Single append-only validation run entry (ADR-018)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID
    validator_version: str
    outcome: ValidationOutcome
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    checked_at: datetime
