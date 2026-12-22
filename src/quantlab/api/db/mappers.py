"""Pure bidirectional mappers between ``quantlab.schemas`` DTOs and ORM models.

Zero commits, zero queries, zero SQLAlchemy leaks into ``quantlab.schemas``,
``quantlab.market_data``, or ``quantlab.engine``.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from quantlab.api.db.models import (
    CurrencyPairModel,
    DataImportJobModel,
    DataProviderModel,
    DataQualityIssueModel,
    DatasetModel,
    DataSourceModel,
    ExchangeModel,
    FxRateModel,
    InstrumentModel,
    MarketModel,
    OhlcvObservationModel,
    ProvenanceRecordModel,
    ValidationResultModel,
)
from quantlab.schemas import (
    AdjustmentMethod,
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    CurrencyPair,
    DataImportJob,
    DataOrigin,
    DataProvider,
    DataQualityIssue,
    Dataset,
    DataSource,
    Exchange,
    Frequency,
    FxRate,
    ImportJobStatus,
    Instrument,
    LicenceStatus,
    Market,
    OhlcvObservation,
    ProvenanceRecord,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    ValidationResult,
    VolumeStatus,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _as_optional_utc(dt: datetime | None) -> datetime | None:
    return None if dt is None else _as_utc(dt)


def _ensure_exact_decimal(value: Decimal, *, field_name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal, got {type(value).__name__}.")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be finite (NaN/Infinity prohibited).")
    # Normalize -0 to 0 while preserving exact trailing precision otherwise.
    if value == 0:
        return Decimal(0)
    return value


def _ensure_optional_exact_decimal(value: Decimal | None, *, field_name: str) -> Decimal | None:
    if value is None:
        return None
    return _ensure_exact_decimal(value, field_name=field_name)


# --- Reference mappers ---


def exchange_to_orm(dto: Exchange) -> ExchangeModel:
    return ExchangeModel(
        id=dto.id,
        code=dto.code,
        name=dto.name,
        timezone=dto.timezone,
        calendar_id=dto.calendar_id,
    )


def exchange_to_schema(model: ExchangeModel) -> Exchange:
    return Exchange(
        id=model.id,
        code=model.code,
        name=model.name,
        timezone=model.timezone,
        calendar_id=model.calendar_id,
    )


def market_to_orm(dto: Market) -> MarketModel:
    return MarketModel(
        id=dto.id,
        code=dto.code,
        exchange_id=dto.exchange_id,
        trading_convention=dto.trading_convention,
    )


def market_to_schema(model: MarketModel) -> Market:
    return Market(
        id=model.id,
        code=model.code,
        exchange_id=model.exchange_id,
        trading_convention=model.trading_convention,
    )


def instrument_to_orm(dto: Instrument, *, id: UUID, market_id: UUID) -> InstrumentModel:
    return InstrumentModel(
        id=dto.id if dto.id is not None else id,
        symbol=dto.symbol,
        name=dto.name,
        asset_class=dto.asset_class,
        market_id=dto.market_id if dto.market_id is not None else market_id,
        quote_currency=dto.quote_currency,
        price_precision=dto.price_precision,
        tick_size=_ensure_optional_exact_decimal(dto.tick_size, field_name="tick_size"),
        exchange_timezone=dto.exchange_timezone,
        calendar_id=dto.calendar_id,
        provider_symbol=dto.provider_symbol,
        availability=dto.availability.value,
    )


def instrument_to_schema(model: InstrumentModel, *, market_code: str) -> Instrument:
    return Instrument(
        id=model.id,
        market_id=model.market_id,
        symbol=model.symbol,
        name=model.name,
        asset_class=model.asset_class,  # type: ignore[arg-type]
        market=market_code,
        quote_currency=model.quote_currency,
        price_precision=model.price_precision,
        tick_size=model.tick_size,
        exchange_timezone=model.exchange_timezone,
        calendar_id=model.calendar_id,
        provider_symbol=model.provider_symbol,
        availability=AvailabilityStatus(model.availability),
    )


def data_provider_to_orm(dto: DataProvider) -> DataProviderModel:
    return DataProviderModel(
        id=dto.id,
        code=dto.code,
        name=dto.name,
        default_origin=dto.default_origin.value,
        licence_status=dto.licence_status.value,
        requires_auth=dto.requires_auth,
        rate_limit_spec=dto.rate_limit_spec,
    )


def data_provider_to_schema(model: DataProviderModel) -> DataProvider:
    return DataProvider(
        id=model.id,
        code=model.code,
        name=model.name,
        default_origin=DataOrigin(model.default_origin),
        licence_status=LicenceStatus(model.licence_status),
        requires_auth=model.requires_auth,
        rate_limit_spec=model.rate_limit_spec,
    )


def data_source_to_orm(dto: DataSource) -> DataSourceModel:
    return DataSourceModel(
        id=dto.id,
        provider_id=dto.provider_id,
        instrument_id=dto.instrument_id,
        provider_symbol=dto.provider_symbol,
        source_timezone=dto.source_timezone,
        bar_label_convention=dto.bar_label_convention.value,
        bar_convention_status=dto.bar_convention_status.value,
    )


def data_source_to_schema(model: DataSourceModel) -> DataSource:
    return DataSource(
        id=model.id,
        provider_id=model.provider_id,
        instrument_id=model.instrument_id,
        provider_symbol=model.provider_symbol,
        source_timezone=model.source_timezone,
        bar_label_convention=BarLabelConvention(model.bar_label_convention),
        bar_convention_status=BarConventionStatus(model.bar_convention_status),
    )


def currency_pair_to_orm(dto: CurrencyPair) -> CurrencyPairModel:
    return CurrencyPairModel(
        id=dto.id,
        base_currency=dto.base_currency,
        quote_currency=dto.quote_currency,
    )


def currency_pair_to_schema(model: CurrencyPairModel) -> CurrencyPair:
    return CurrencyPair(
        id=model.id,
        base_currency=model.base_currency,
        quote_currency=model.quote_currency,
    )


# --- Market data mappers ---


def dataset_to_orm(dto: Dataset) -> DatasetModel:
    return DatasetModel(
        id=dto.id,
        parent_dataset_id=dto.parent_dataset_id,
        version_number=dto.version_number,
        instrument_id=dto.instrument_id,
        provider_id=dto.provider_id,
        source_dataset_id=dto.source_dataset_id,
        data_origin=dto.data_origin.value,
        temporal_class=dto.temporal_class.value,
        is_synthetic=dto.is_synthetic,
        frequency=dto.frequency.value,
        adjustment_method=dto.adjustment_method.value,
        quote_currency=dto.quote_currency,
        effective_source_timezone=dto.effective_source_timezone,
        effective_calendar_id=dto.effective_calendar_id,
        effective_bar_label_convention=dto.effective_bar_label_convention.value,
        effective_bar_convention_status=dto.effective_bar_convention_status.value,
        content_hash=dto.content_hash,
        retrieved_at=_as_utc(dto.retrieved_at),
    )


def dataset_to_schema(model: DatasetModel) -> Dataset:
    return Dataset(
        id=model.id,
        parent_dataset_id=model.parent_dataset_id,
        version_number=model.version_number,
        instrument_id=model.instrument_id,
        provider_id=model.provider_id,
        source_dataset_id=model.source_dataset_id,
        data_origin=DataOrigin(model.data_origin),
        temporal_class=TemporalClass(model.temporal_class),
        is_synthetic=model.is_synthetic,
        frequency=Frequency(model.frequency),
        adjustment_method=AdjustmentMethod(model.adjustment_method),
        quote_currency=model.quote_currency,
        effective_source_timezone=model.effective_source_timezone,
        effective_calendar_id=model.effective_calendar_id,
        effective_bar_label_convention=BarLabelConvention(model.effective_bar_label_convention),
        effective_bar_convention_status=BarConventionStatus(
            model.effective_bar_convention_status
        ),
        content_hash=model.content_hash,
        retrieved_at=_as_utc(model.retrieved_at),
    )


def observation_to_orm(
    dto: OhlcvObservation,
    *,
    disposition: str,
    issue_codes: tuple[str, ...] = (),
) -> OhlcvObservationModel:
    if disposition not in ("accepted", "warning", "quarantined", "rejected"):
        raise ValueError(f"Invalid observation disposition: {disposition!r}.")
    return OhlcvObservationModel(
        id=dto.id,
        dataset_id=dto.dataset_id,
        source_row_number=dto.source_row_number,
        ts_utc=_as_optional_utc(dto.ts_utc),
        session_date=dto.session_date,
        source_timestamp=dto.source_timestamp,
        source_tz=dto.source_tz,
        open=_ensure_exact_decimal(dto.open, field_name="open"),
        high=_ensure_exact_decimal(dto.high, field_name="high"),
        low=_ensure_exact_decimal(dto.low, field_name="low"),
        close=_ensure_exact_decimal(dto.close, field_name="close"),
        volume=_ensure_optional_exact_decimal(dto.volume, field_name="volume"),
        volume_status=dto.volume_status.value,
        disposition=disposition,
        issue_codes=list(issue_codes),
        revision_of=dto.revision_of,
    )


def observation_to_schema(model: OhlcvObservationModel) -> OhlcvObservation:
    return OhlcvObservation(
        id=model.id,
        dataset_id=model.dataset_id,
        source_row_number=model.source_row_number,
        ts_utc=_as_optional_utc(model.ts_utc),
        session_date=model.session_date,
        source_timestamp=model.source_timestamp,
        source_tz=model.source_tz,
        open=model.open,
        high=model.high,
        low=model.low,
        close=model.close,
        volume=model.volume,
        volume_status=VolumeStatus(model.volume_status),
        revision_of=model.revision_of,
    )


def fx_rate_to_orm(dto: FxRate) -> FxRateModel:
    return FxRateModel(
        id=dto.id,
        dataset_id=dto.dataset_id,
        currency_pair_id=dto.currency_pair_id,
        ts_utc=_as_utc(dto.ts_utc),
        source_timestamp=dto.source_timestamp,
        source_tz=dto.source_tz,
        rate=_ensure_exact_decimal(dto.rate, field_name="rate"),
        is_inverted=dto.is_inverted,
    )


def fx_rate_to_schema(model: FxRateModel) -> FxRate:
    return FxRate(
        id=model.id,
        dataset_id=model.dataset_id,
        currency_pair_id=model.currency_pair_id,
        ts_utc=_as_utc(model.ts_utc),
        source_timestamp=model.source_timestamp,
        source_tz=model.source_tz,
        rate=model.rate,
        is_inverted=model.is_inverted,
    )


# --- Governance mappers ---


def import_job_to_orm(dto: DataImportJob) -> DataImportJobModel:
    return DataImportJobModel(
        id=dto.id,
        dataset_id=dto.dataset_id,
        provider_id=dto.provider_id,
        status=dto.status.value,
        file_name=dto.file_name,
        file_hash=dto.file_hash,
        rows_received=dto.rows_received,
        rows_accepted=dto.rows_accepted,
        rows_rejected=dto.rows_rejected,
        idempotency_key=dto.idempotency_key,
        created_at=_as_utc(dto.created_at),
        completed_at=_as_optional_utc(dto.completed_at),
    )


def import_job_to_schema(model: DataImportJobModel) -> DataImportJob:
    return DataImportJob(
        id=model.id,
        dataset_id=model.dataset_id,
        provider_id=model.provider_id,
        status=ImportJobStatus(model.status),
        file_name=model.file_name,
        file_hash=model.file_hash,
        rows_received=model.rows_received,
        rows_accepted=model.rows_accepted,
        rows_rejected=model.rows_rejected,
        idempotency_key=model.idempotency_key,
        created_at=_as_utc(model.created_at),
        completed_at=_as_optional_utc(model.completed_at),
    )


def validation_result_to_orm(dto: ValidationResult) -> ValidationResultModel:
    return ValidationResultModel(
        id=dto.id,
        dataset_id=dto.dataset_id,
        validator_version=dto.validator_version,
        outcome=dto.outcome.value,
        critical_count=dto.critical_count,
        high_count=dto.high_count,
        medium_count=dto.medium_count,
        low_count=dto.low_count,
        checked_at=_as_utc(dto.checked_at),
    )


def validation_result_to_schema(model: ValidationResultModel) -> ValidationResult:
    return ValidationResult(
        id=model.id,
        dataset_id=model.dataset_id,
        validator_version=model.validator_version,
        outcome=ValidationOutcome(model.outcome),
        critical_count=model.critical_count,
        high_count=model.high_count,
        medium_count=model.medium_count,
        low_count=model.low_count,
        checked_at=_as_utc(model.checked_at),
    )


def quality_issue_to_orm(dto: DataQualityIssue) -> DataQualityIssueModel:
    return DataQualityIssueModel(
        id=dto.id,
        validation_result_id=dto.validation_result_id,
        severity=dto.severity.value,
        rule_code=dto.rule_code,
        row_number=dto.row_number,
        field_name=dto.field_name,
        message=dto.message,
        raw_value=dto.raw_value,
    )


def quality_issue_to_schema(model: DataQualityIssueModel) -> DataQualityIssue:
    return DataQualityIssue(
        id=model.id,
        validation_result_id=model.validation_result_id,
        severity=QualitySeverity(model.severity),
        rule_code=model.rule_code,
        row_number=model.row_number,
        field_name=model.field_name,
        message=model.message,
        raw_value=model.raw_value,
    )


def provenance_to_orm(dto: ProvenanceRecord) -> ProvenanceRecordModel:
    return ProvenanceRecordModel(
        id=dto.id,
        dataset_id=dto.dataset_id,
        data_origin=dto.data_origin.value,
        temporal_class=dto.temporal_class.value,
        is_synthetic=dto.is_synthetic,
        provider_id=dto.provider_id,
        source_reference=dto.source_reference,
        licence_id=dto.licence_id,
        rights_attested_at=_as_optional_utc(dto.rights_attested_at),
        rights_attestation_scope=dto.rights_attestation_scope,
        rights_attestation_actor=dto.rights_attestation_actor,
        rights_attestation_note=dto.rights_attestation_note,
        content_hash=dto.content_hash,
        created_at=_as_utc(dto.created_at),
    )


def provenance_to_schema(model: ProvenanceRecordModel) -> ProvenanceRecord:
    return ProvenanceRecord(
        id=model.id,
        dataset_id=model.dataset_id,
        data_origin=DataOrigin(model.data_origin),
        temporal_class=TemporalClass(model.temporal_class),
        is_synthetic=model.is_synthetic,
        provider_id=model.provider_id,
        source_reference=model.source_reference,
        licence_id=model.licence_id,
        rights_attested_at=_as_optional_utc(model.rights_attested_at),
        rights_attestation_scope=model.rights_attestation_scope,
        rights_attestation_actor=model.rights_attestation_actor,
        rights_attestation_note=model.rights_attestation_note,
        content_hash=model.content_hash,
        created_at=_as_utc(model.created_at),
    )
