"""Phase 2 Step 2.7 Market Data API orchestration service.

Thin application boundary bridging HTTP routes with accepted Steps 2.1–2.6:
- CSV import -> ``CsvMarketDataProvider`` -> ``normalize_and_validate`` -> ``MarketDataPersistenceService``
- Synthetic generation -> ``SyntheticMarketDataProvider`` -> ``normalize_and_validate`` -> ``MarketDataPersistenceService``
- Dataset discovery, quality reports & 3-mode cursor-paginated observation retrieval.

Zero SQL/parsing duplication; zero FastAPI imports; zero ORM leaks.
"""

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, sessionmaker

from quantlab.api.db.mappers import validation_result_to_schema
from quantlab.api.db.models import DataImportJobModel, DatasetModel, OhlcvObservationModel
from quantlab.api.db.repositories import (
    DatasetRepository,
    ImportJobRepository,
    ReferenceRepository,
    ValidationRepository,
)
from quantlab.api.services.cursor import (
    CursorValidationError,
    OrderByField,
    SortDirection,
    compute_filter_hash,
    decode_cursor,
    encode_cursor,
)
from quantlab.api.services.instrument_registry import (
    InstrumentRegistryEntry,
    get_instrument,
)
from quantlab.api.services.market_data_api_schemas import (
    CsvImportRequest,
    DatasetDetailDTO,
    DatasetPageDTO,
    DatasetSummaryDTO,
    ImportDatasetResponse,
    ImportJobDTO,
    ImportJobPageDTO,
    ObservationDTO,
    ObservationPageDTO,
    ProvenanceDTO,
    QualityIssueDTO,
    QualityReportDTO,
    RetrievalMode,
    SyntheticDatasetApiRequest,
    ValidationHistoryItemDTO,
)
from quantlab.api.services.market_data_persistence import (
    ImportJobConflictError,
    MarketDataPersistenceService,
    PersistenceWorkflowError,
)
from quantlab.market_data.normalization.service import (
    EligibilityDecision,
    evaluate_analytical_eligibility,
    normalize_and_validate,
)
from quantlab.market_data.providers.base import SymbolMapping
from quantlab.market_data.providers.csv_provider import (
    DEFAULT_MAX_FILE_BYTES,
    CsvAcquisitionRequest,
    CsvColumnMapping,
    CsvMarketDataProvider,
    CsvRightsAttestation,
    sanitize_filename,
)
from quantlab.market_data.providers.errors import (
    EntitlementRestrictedError,
    InvalidSourceMetadataError,
    MalformedResponseError,
    ProviderError,
)
from quantlab.market_data.providers.synthetic_provider import (
    SYNTHETIC_NOTICE,
    SyntheticGenerationRequest,
    SyntheticMarketDataProvider,
)
from quantlab.schemas import (
    AdjustmentMethod,
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Dataset,
    Frequency,
    ImportJobStatus,
    LicenceStatus,
    ProvenanceRecord,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    ValidationResult,
    VolumeStatus,
)

MAX_OBSERVATION_PAGE_LIMIT = 5_000
MAX_DATASET_PAGE_LIMIT = 200


class ApiServiceError(Exception):
    """Base error mapped cleanly to safe HTTP responses by routes."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


def _require_registry_instrument(identifier: str) -> InstrumentRegistryEntry:
    entry = get_instrument(identifier)
    if entry is None:
        raise ApiServiceError(
            404,
            "INSTRUMENT_NOT_FOUND",
            f"Instrument {identifier!r} is not in the active ADR-006 registry.",
        )
    return entry


def _evaluate_dataset_state(
    session: Session,
    ds: DatasetModel,
) -> tuple[ValidationResult | None, bool, EligibilityDecision]:
    ref_repo = ReferenceRepository(session)
    provider = ref_repo.get_provider_by_id(ds.provider_id)
    instrument = ref_repo.get_instrument_by_id(ds.instrument_id)
    if provider is None or instrument is None:
        decision = EligibilityDecision(
            analytical_eligible=False,
            reasons=("Missing provider or instrument reference metadata.",),
        )
        return None, True, decision

    latest_pair = ValidationRepository(session).get_latest_result_with_summary(ds.id)
    latest_vr = validation_result_to_schema(latest_pair[0]) if latest_pair is not None else None
    summary = latest_pair[1] if latest_pair is not None else None
    issues_truncated = True if summary is None else summary.issues_truncated

    eff_conv = (
        BarConventionStatus(summary.effective_bar_convention_status)
        if summary is not None
        else BarConventionStatus(ds.effective_bar_convention_status)
    )
    if (
        BarConventionStatus(ds.effective_bar_convention_status) != BarConventionStatus.CONFIRMED
        or eff_conv != BarConventionStatus.CONFIRMED
    ):
        eff_conv = BarConventionStatus.UNCONFIRMED

    decision = evaluate_analytical_eligibility(
        latest_validation=latest_vr,
        bar_convention_status=eff_conv,
        provider_code=provider.code,
        licence_status=LicenceStatus(provider.licence_status),
        availability=AvailabilityStatus(instrument.availability),
        data_origin=DataOrigin(ds.data_origin),
        temporal_class=TemporalClass(ds.temporal_class),
        is_synthetic=ds.is_synthetic,
        source_enabled=(instrument.availability == AvailabilityStatus.ENABLED.value),
        issues_truncated=issues_truncated,
    )
    return latest_vr, issues_truncated, decision


def _dataset_summary(
    ds: DatasetModel,
    latest_vr: ValidationResult | None,
    decision: EligibilityDecision,
) -> DatasetSummaryDTO:
    return DatasetSummaryDTO(
        id=ds.id,
        parent_dataset_id=ds.parent_dataset_id,
        version_number=ds.version_number,
        instrument_id=ds.instrument_id,
        provider_id=ds.provider_id,
        data_origin=DataOrigin(ds.data_origin),
        temporal_class=TemporalClass(ds.temporal_class),
        is_synthetic=ds.is_synthetic,
        synthetic_notice=SYNTHETIC_NOTICE if ds.is_synthetic else None,
        frequency=Frequency(ds.frequency),
        adjustment_method=AdjustmentMethod(ds.adjustment_method),
        quote_currency=ds.quote_currency,
        effective_source_timezone=ds.effective_source_timezone,
        effective_calendar_id=ds.effective_calendar_id,
        effective_bar_label_convention=BarLabelConvention(ds.effective_bar_label_convention),
        effective_bar_convention_status=BarConventionStatus(ds.effective_bar_convention_status),
        content_hash=ds.content_hash,
        retrieved_at=ds.retrieved_at.astimezone(UTC),
        current_data_status=latest_vr.outcome if latest_vr is not None else None,
        analytical_eligible=decision.analytical_eligible,
    )


class MarketDataApiService:
    """Orchestrates Step 2.7 endpoints over the accepted Step 2.1–2.6 layers."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._persistence = MarketDataPersistenceService(session_factory)

    def _resolve_provider_id(self, provider_code: str) -> UUID:
        with self._session_factory() as session:
            provider = ReferenceRepository(session).get_provider_by_code(provider_code)
            if provider is None:
                raise ApiServiceError(
                    503,
                    "PROVIDER_NOT_CONFIGURED",
                    f"Data provider {provider_code!r} is not provisioned in the database.",
                )
            return provider.id

    # --- CSV Import ---

    def import_csv(
        self,
        req: CsvImportRequest,
        *,
        idempotency_key: str | None = None,
    ) -> ImportDatasetResponse:
        """JSON compatibility wrapper delegating straight to ``import_csv_bytes``."""
        return self.import_csv_bytes(
            raw_bytes=req.csv_content.encode("utf-8"),
            instrument=req.instrument,
            file_name=req.file_name,
            temporal_class=req.temporal_class,
            frequency=req.frequency,
            adjustment_method=req.adjustment_method,
            source_timezone=req.source_timezone,
            calendar_id=req.calendar_id,
            bar_label_convention=req.bar_label_convention,
            bar_convention_status=req.bar_convention_status,
            column_mapping=CsvColumnMapping(
                timestamp=req.column_mapping.timestamp,
                open=req.column_mapping.open,
                high=req.column_mapping.high,
                low=req.column_mapping.low,
                close=req.column_mapping.close,
                volume=req.column_mapping.volume,
            ),
            attestation_scope=req.rights_attestation.scope,
            attestation_actor=req.rights_attestation.actor,
            attestation_note=req.rights_attestation.note,
            attestation_at=req.rights_attestation.attested_at,
            parent_dataset_id=req.parent_dataset_id,
            version_number=req.version_number,
            idempotency_key=idempotency_key,
        )

    def import_csv_bytes(
        self,
        *,
        raw_bytes: bytes,
        instrument: str,
        file_name: str,
        temporal_class: TemporalClass,
        column_mapping: CsvColumnMapping,
        attestation_scope: str,
        attestation_actor: str,
        frequency: Frequency = Frequency.D1,
        adjustment_method: AdjustmentMethod = AdjustmentMethod.RAW,
        source_timezone: str | None = None,
        calendar_id: str | None = None,
        bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED,
        bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED,
        attestation_note: str | None = None,
        attestation_at: datetime | None = None,
        parent_dataset_id: UUID | None = None,
        version_number: int = 1,
        idempotency_key: str | None = None,
    ) -> ImportDatasetResponse:
        """Authoritative single CSV ingestion path shared by multipart & JSON routes."""
        entry = _require_registry_instrument(instrument)
        if temporal_class == TemporalClass.NOT_APPLICABLE:
            raise ApiServiceError(
                422,
                "INVALID_TEMPORAL_CLASS",
                "User-uploaded CSV requires explicit temporal_class ('historical', 'delayed', or 'live').",
            )
        if len(raw_bytes) == 0:
            raise ApiServiceError(422, "EMPTY_CSV", "Uploaded CSV payload is empty.")
        if len(raw_bytes) > DEFAULT_MAX_FILE_BYTES:
            raise ApiServiceError(
                413,
                "PAYLOAD_TOO_LARGE",
                f"CSV payload exceeds maximum size of {DEFAULT_MAX_FILE_BYTES} bytes.",
            )

        safe_name = sanitize_filename(file_name)
        now = datetime.now(UTC)
        try:
            acquisition = CsvMarketDataProvider().acquire_from_bytes(
                CsvAcquisitionRequest(
                    raw_bytes=raw_bytes,
                    file_name=safe_name,
                    mapping=SymbolMapping(
                        provider_code="user_csv",
                        provider_symbol=entry.symbol,
                        canonical_symbol=entry.symbol,
                        instrument_id=entry.id,
                    ),
                    temporal_class=temporal_class,
                    frequency=frequency,
                    source_timezone=source_timezone or entry.exchange_timezone,
                    calendar_id=calendar_id or entry.calendar_id,
                    bar_label_convention=bar_label_convention,
                    bar_convention_status=bar_convention_status,
                    column_mapping=column_mapping,
                    rights_attestation=CsvRightsAttestation(
                        scope=attestation_scope,
                        actor=attestation_actor,
                        note=attestation_note,
                        attested_at=attestation_at or now,
                    ),
                    retrieved_at=now,
                )
            )
        except EntitlementRestrictedError as exc:
            raise ApiServiceError(403, "ENTITLEMENT_RESTRICTED", exc.message) from exc
        except (InvalidSourceMetadataError, MalformedResponseError, ValueError) as exc:
            raise ApiServiceError(422, "INVALID_CSV_REQUEST", str(exc)) from exc
        except ProviderError as exc:
            raise ApiServiceError(422, "PROVIDER_ERROR", exc.message) from exc

        provider_id = self._resolve_provider_id("user_csv")
        reg = self._persistence.register_import_job(
            provider_id=provider_id,
            file_name=safe_name,
            file_hash=acquisition.source_metadata.get("file_sha256"),
            idempotency_key=idempotency_key,
        )
        if reg.already_existed:
            return ImportDatasetResponse(
                job_id=reg.job_id,
                already_existed=True,
                job_status=reg.status,
                dataset_id=reg.dataset_id,
                instrument_symbol=entry.symbol,
            )

        dataset_id = uuid4()
        report = normalize_and_validate(acquisition, dataset_id=dataset_id, checked_at=now)
        content_hash = str(acquisition.source_metadata.get("file_sha256", "0" * 64))
        dataset = Dataset(
            id=dataset_id,
            parent_dataset_id=parent_dataset_id,
            version_number=version_number,
            instrument_id=entry.id,
            provider_id=provider_id,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            frequency=frequency,
            adjustment_method=adjustment_method,
            quote_currency=entry.quote_currency,
            effective_source_timezone=acquisition.source_timezone or "UTC",
            effective_calendar_id=str(
                acquisition.source_metadata.get("calendar_id") or entry.calendar_id or "UNKNOWN"
            ),
            effective_bar_label_convention=acquisition.bar_label_convention,
            effective_bar_convention_status=report.effective_bar_convention_status,
            content_hash=content_hash,
            retrieved_at=now,
        )
        provenance = ProvenanceRecord(
            id=uuid4(),
            dataset_id=dataset_id,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            provider_id=provider_id,
            source_reference=f"upload:{safe_name}",
            rights_attested_at=attestation_at or now,
            rights_attestation_scope=attestation_scope,
            rights_attestation_actor=attestation_actor,
            rights_attestation_note=attestation_note,
            content_hash=content_hash,
            created_at=now,
        )
        try:
            persisted = self._persistence.persist_validated_dataset(
                job_id=reg.job_id,
                dataset=dataset,
                provenance=provenance,
                report=report,
            )
        except ImportJobConflictError as exc:
            raise ApiServiceError(409, "IMPORT_CONFLICT", str(exc)) from exc
        except PersistenceWorkflowError as exc:
            raise ApiServiceError(500, "PERSISTENCE_FAILED", str(exc)) from exc

        return ImportDatasetResponse(
            job_id=persisted.job_id,
            already_existed=False,
            job_status=persisted.terminal_status,
            dataset_id=persisted.dataset_id,
            instrument_symbol=entry.symbol,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            validation_result_id=persisted.validation_result_id,
            validation_outcome=report.validation_result.outcome,
            observations_persisted=persisted.observations_persisted,
            accepted_count=report.accepted_count,
            warning_count=report.warning_count,
            quarantined_count=report.quarantined_count,
            rejected_count=report.rejected_count,
            issues_truncated=report.issues_truncated,
            total_issue_count=report.total_issue_count,
            analytical_eligible=(
                report.validation_result.outcome == ValidationOutcome.VALID
                and not report.issues_truncated
                and report.effective_bar_convention_status == BarConventionStatus.CONFIRMED
            ),
        )

    # --- Synthetic generation ---

    def generate_synthetic(
        self,
        req: SyntheticDatasetApiRequest,
        *,
        idempotency_key: str | None = None,
    ) -> ImportDatasetResponse:
        entry = _require_registry_instrument(req.instrument)
        now = datetime.now(UTC)
        try:
            acquisition = SyntheticMarketDataProvider().generate_ohlcv(
                SyntheticGenerationRequest(
                    mapping=SymbolMapping(
                        provider_code="synthetic_gbm",
                        provider_symbol=f"SYNTH:{entry.symbol}",
                        canonical_symbol=entry.symbol,
                        instrument_id=entry.id,
                    ),
                    starting_price=req.starting_price,
                    mu_annual=req.mu_annual,
                    sigma_annual=req.sigma_annual,
                    periods_per_year=req.periods_per_year,
                    n_bars=req.n_bars,
                    frequency=req.frequency,
                    seed=req.seed,
                    start_ts_utc=req.start_ts_utc,
                    wick_vol_ratio=req.wick_vol_ratio,
                    generated_at=now,
                )
            )
        except (InvalidSourceMetadataError, MalformedResponseError, ValueError) as exc:
            raise ApiServiceError(422, "INVALID_SYNTHETIC_REQUEST", str(exc)) from exc
        except ProviderError as exc:
            raise ApiServiceError(422, "PROVIDER_ERROR", exc.message) from exc

        provider_id = self._resolve_provider_id("synthetic_gbm")
        reg = self._persistence.register_import_job(
            provider_id=provider_id,
            file_name=f"synthetic_{entry.symbol.lower()}_seed_{req.seed}.json",
            idempotency_key=idempotency_key,
        )
        if reg.already_existed:
            return ImportDatasetResponse(
                job_id=reg.job_id,
                already_existed=True,
                job_status=reg.status,
                dataset_id=reg.dataset_id,
                instrument_symbol=entry.symbol,
                data_origin=DataOrigin.SYNTHETIC,
                temporal_class=TemporalClass.NOT_APPLICABLE,
                is_synthetic=True,
                synthetic_notice=SYNTHETIC_NOTICE,
            )

        dataset_id = uuid4()
        report = normalize_and_validate(acquisition, dataset_id=dataset_id, checked_at=now)
        content_hash = compute_filter_hash(
            {
                "symbol": entry.symbol,
                "seed": req.seed,
                "n_bars": req.n_bars,
                "frequency": req.frequency.value,
                "starting_price": req.starting_price,
                "mu_annual": req.mu_annual,
                "sigma_annual": req.sigma_annual,
                "periods_per_year": req.periods_per_year,
                "start_ts_utc": req.start_ts_utc.astimezone(UTC).isoformat(),
                "wick_vol_ratio": req.wick_vol_ratio,
            }
        )
        dataset = Dataset(
            id=dataset_id,
            parent_dataset_id=None,
            version_number=1,
            instrument_id=entry.id,
            provider_id=provider_id,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
            is_synthetic=True,
            frequency=req.frequency,
            adjustment_method=AdjustmentMethod.RAW,
            quote_currency=entry.quote_currency,
            effective_source_timezone="UTC",
            effective_calendar_id="uniform_utc_no_exchange_calendar",
            effective_bar_label_convention=acquisition.bar_label_convention,
            effective_bar_convention_status=report.effective_bar_convention_status,
            content_hash=content_hash,
            retrieved_at=now,
        )
        provenance = ProvenanceRecord(
            id=uuid4(),
            dataset_id=dataset_id,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
            is_synthetic=True,
            provider_id=provider_id,
            source_reference=f"synthetic:gbm_half_normal_wick:seed={req.seed}",
            content_hash=content_hash,
            created_at=now,
        )
        try:
            persisted = self._persistence.persist_validated_dataset(
                job_id=reg.job_id,
                dataset=dataset,
                provenance=provenance,
                report=report,
            )
        except ImportJobConflictError as exc:
            raise ApiServiceError(409, "IMPORT_CONFLICT", str(exc)) from exc
        except PersistenceWorkflowError as exc:
            raise ApiServiceError(500, "PERSISTENCE_FAILED", str(exc)) from exc

        return ImportDatasetResponse(
            job_id=persisted.job_id,
            already_existed=False,
            job_status=persisted.terminal_status,
            dataset_id=persisted.dataset_id,
            instrument_symbol=entry.symbol,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
            is_synthetic=True,
            synthetic_notice=SYNTHETIC_NOTICE,
            validation_result_id=persisted.validation_result_id,
            validation_outcome=report.validation_result.outcome,
            observations_persisted=persisted.observations_persisted,
            accepted_count=report.accepted_count,
            warning_count=report.warning_count,
            quarantined_count=report.quarantined_count,
            rejected_count=report.rejected_count,
            issues_truncated=report.issues_truncated,
            total_issue_count=report.total_issue_count,
            analytical_eligible=(
                report.validation_result.outcome == ValidationOutcome.VALID
                and not report.issues_truncated
            ),
        )

    # --- Dataset discovery & quality report ---

    def list_datasets(
        self,
        *,
        instrument_id: UUID | None = None,
        frequency: Frequency | None = None,
        data_origin: DataOrigin | None = None,
        temporal_class: TemporalClass | None = None,
        is_synthetic: bool | None = None,
        limit: int = 50,
    ) -> DatasetPageDTO:
        bounded_limit = max(1, min(limit, MAX_DATASET_PAGE_LIMIT))
        with self._session_factory() as session:
            stmt = select(DatasetModel)
            if instrument_id is not None:
                stmt = stmt.where(DatasetModel.instrument_id == instrument_id)
            if frequency is not None:
                stmt = stmt.where(DatasetModel.frequency == frequency.value)
            if data_origin is not None:
                stmt = stmt.where(DatasetModel.data_origin == data_origin.value)
            if temporal_class is not None:
                stmt = stmt.where(DatasetModel.temporal_class == temporal_class.value)
            if is_synthetic is not None:
                stmt = stmt.where(DatasetModel.is_synthetic.is_(is_synthetic))
            stmt = stmt.order_by(DatasetModel.retrieved_at.desc(), DatasetModel.id.desc()).limit(
                bounded_limit
            )
            models = list(session.scalars(stmt).all())
            items: list[DatasetSummaryDTO] = []
            for ds in models:
                latest_vr, _trunc, decision = _evaluate_dataset_state(session, ds)
                items.append(_dataset_summary(ds, latest_vr, decision))
            return DatasetPageDTO(items=items, next_cursor=None, limit=bounded_limit)

    def get_dataset(self, dataset_id: UUID) -> DatasetDetailDTO:
        with self._session_factory() as session:
            ds_repo = DatasetRepository(session)
            ds = ds_repo.get_by_id(dataset_id)
            if ds is None:
                raise ApiServiceError(404, "DATASET_NOT_FOUND", f"Dataset {dataset_id} not found.")
            latest_vr, _trunc, decision = _evaluate_dataset_state(session, ds)
            prov = ds_repo.get_provenance(dataset_id)
            base = _dataset_summary(ds, latest_vr, decision)
            prov_dto = (
                ProvenanceDTO(
                    id=prov.id,
                    dataset_id=prov.dataset_id,
                    data_origin=DataOrigin(prov.data_origin),
                    temporal_class=TemporalClass(prov.temporal_class),
                    is_synthetic=prov.is_synthetic,
                    provider_id=prov.provider_id,
                    source_reference=prov.source_reference,
                    licence_id=prov.licence_id,
                    rights_attested_at=(
                        prov.rights_attested_at.astimezone(UTC)
                        if prov.rights_attested_at is not None
                        else None
                    ),
                    rights_attestation_scope=prov.rights_attestation_scope,
                    rights_attestation_actor=prov.rights_attestation_actor,
                    content_hash=prov.content_hash,
                    created_at=prov.created_at.astimezone(UTC),
                )
                if prov is not None
                else None
            )
            return DatasetDetailDTO(
                **base.model_dump(),
                provenance=prov_dto,
                eligibility_reasons=decision.reasons,
            )

    def get_quality_report(self, dataset_id: UUID) -> QualityReportDTO:
        with self._session_factory() as session:
            ds = DatasetRepository(session).get_by_id(dataset_id)
            if ds is None:
                raise ApiServiceError(404, "DATASET_NOT_FOUND", f"Dataset {dataset_id} not found.")
            latest_vr, issues_truncated, decision = _evaluate_dataset_state(session, ds)
            val_repo = ValidationRepository(session)
            pair = val_repo.get_latest_result_with_summary(dataset_id)
            if pair is None or latest_vr is None:
                return QualityReportDTO(
                    dataset_id=dataset_id,
                    issues_truncated=True,
                    analytical_eligible=False,
                    eligibility_reasons=decision.reasons,
                )
            _vr_model, summary = pair
            issues = val_repo.list_issues(latest_vr.id)
            return QualityReportDTO(
                dataset_id=dataset_id,
                validation_result_id=latest_vr.id,
                validator_version=latest_vr.validator_version,
                normalization_version=summary.normalization_version if summary else None,
                outcome=latest_vr.outcome,
                checked_at=latest_vr.checked_at,
                critical_count=latest_vr.critical_count,
                high_count=latest_vr.high_count,
                medium_count=latest_vr.medium_count,
                low_count=latest_vr.low_count,
                informational_count=summary.informational_count if summary else 0,
                total_issue_count=summary.total_issue_count if summary else len(issues),
                issues_truncated=issues_truncated,
                accepted_count=summary.accepted_count if summary else 0,
                warning_count=summary.warning_count if summary else 0,
                quarantined_count=summary.quarantined_count if summary else 0,
                rejected_count=summary.rejected_count if summary else 0,
                effective_bar_convention_status=(
                    BarConventionStatus(summary.effective_bar_convention_status)
                    if summary is not None
                    else BarConventionStatus(ds.effective_bar_convention_status)
                ),
                analytical_eligible=decision.analytical_eligible,
                eligibility_reasons=decision.reasons,
                issues=tuple(
                    QualityIssueDTO(
                        id=i.id,
                        validation_result_id=i.validation_result_id,
                        severity=QualitySeverity(i.severity),
                        rule_code=i.rule_code,
                        row_number=i.row_number,
                        field_name=i.field_name,
                        message=i.message,
                        raw_value=i.raw_value,
                    )
                    for i in issues
                ),
            )

    # --- 3-mode cursor-paginated observation retrieval ---

    def get_observations(
        self,
        dataset_id: UUID,
        *,
        mode: RetrievalMode = "eligible",
        start_utc: datetime | None = None,
        end_utc: datetime | None = None,
        session_date_start: date | None = None,
        session_date_end: date | None = None,
        order_by: OrderByField | None = None,
        direction: SortDirection = "asc",
        limit: int = 1_000,
        cursor: str | None = None,
    ) -> ObservationPageDTO:
        if limit < 1 or limit > MAX_OBSERVATION_PAGE_LIMIT:
            raise ApiServiceError(
                422,
                "INVALID_LIMIT",
                f"limit must be within [1, {MAX_OBSERVATION_PAGE_LIMIT}].",
            )
        if start_utc is not None and end_utc is not None and start_utc > end_utc:
            raise ApiServiceError(422, "INVALID_DATE_RANGE", "start_utc must be <= end_utc.")
        if (
            session_date_start is not None
            and session_date_end is not None
            and session_date_start > session_date_end
        ):
            raise ApiServiceError(
                422, "INVALID_DATE_RANGE", "session_date_start must be <= session_date_end."
            )

        with self._session_factory() as session:
            ds = DatasetRepository(session).get_by_id(dataset_id)
            if ds is None:
                raise ApiServiceError(404, "DATASET_NOT_FOUND", f"Dataset {dataset_id} not found.")
            _latest_vr, _trunc, decision = _evaluate_dataset_state(session, ds)

            effective_order: OrderByField = order_by or (
                "ts_utc"
                if ds.effective_bar_convention_status == BarConventionStatus.CONFIRMED.value
                else "source_row"
            )
            filter_hash = compute_filter_hash(
                {
                    "mode": mode,
                    "start_utc": start_utc.astimezone(UTC).isoformat() if start_utc else None,
                    "end_utc": end_utc.astimezone(UTC).isoformat() if end_utc else None,
                    "session_date_start": (
                        session_date_start.isoformat() if session_date_start else None
                    ),
                    "session_date_end": (
                        session_date_end.isoformat() if session_date_end else None
                    ),
                }
            )
            decoded = None
            if cursor is not None:
                try:
                    decoded = decode_cursor(
                        cursor,
                        expected_scope_id=dataset_id,
                        expected_order_by=effective_order,
                        expected_direction=direction,
                        expected_filter_hash=filter_hash,
                    )
                except CursorValidationError as exc:
                    raise ApiServiceError(422, "INVALID_CURSOR", str(exc)) from exc

            if mode == "eligible" and not decision.analytical_eligible:
                return ObservationPageDTO(
                    dataset_id=dataset_id,
                    mode=mode,
                    order_by=effective_order,
                    direction=direction,
                    is_synthetic=ds.is_synthetic,
                    synthetic_notice=SYNTHETIC_NOTICE if ds.is_synthetic else None,
                    analytical_eligible=False,
                    items=[],
                    next_cursor=None,
                    limit=limit,
                )

            if effective_order == "ts_utc":
                has_null_ts = session.scalar(
                    select(OhlcvObservationModel.id)
                    .where(
                        OhlcvObservationModel.dataset_id == dataset_id,
                        OhlcvObservationModel.ts_utc.is_(None),
                    )
                    .limit(1)
                )
                if has_null_ts is not None:
                    raise ApiServiceError(
                        422,
                        "NULL_TIMESTAMP_ORDERING_NOT_ALLOWED",
                        "order_by='ts_utc' is disallowed for datasets containing NULL ts_utc; use order_by='source_row' or 'session_date'.",
                    )

            stmt = select(OhlcvObservationModel).where(
                OhlcvObservationModel.dataset_id == dataset_id
            )
            if mode == "eligible":
                stmt = stmt.where(
                    OhlcvObservationModel.disposition.in_(("accepted", "warning"))
                )
            if start_utc is not None:
                stmt = stmt.where(OhlcvObservationModel.ts_utc >= start_utc)
            if end_utc is not None:
                stmt = stmt.where(OhlcvObservationModel.ts_utc <= end_utc)
            if session_date_start is not None:
                stmt = stmt.where(OhlcvObservationModel.session_date >= session_date_start)
            if session_date_end is not None:
                stmt = stmt.where(OhlcvObservationModel.session_date <= session_date_end)

            if decoded is not None:
                if effective_order == "source_row":
                    if direction == "asc":
                        stmt = stmt.where(
                            OhlcvObservationModel.source_row_number
                            > decoded.last_source_row_number
                        )
                    else:
                        stmt = stmt.where(
                            OhlcvObservationModel.source_row_number
                            < decoded.last_source_row_number
                        )
                elif effective_order == "ts_utc" and decoded.last_ts_utc is not None:
                    if direction == "asc":
                        stmt = stmt.where(
                            or_(
                                OhlcvObservationModel.ts_utc > decoded.last_ts_utc,
                                and_(
                                    OhlcvObservationModel.ts_utc == decoded.last_ts_utc,
                                    OhlcvObservationModel.source_row_number
                                    > decoded.last_source_row_number,
                                ),
                            )
                        )
                    else:
                        stmt = stmt.where(
                            or_(
                                OhlcvObservationModel.ts_utc < decoded.last_ts_utc,
                                and_(
                                    OhlcvObservationModel.ts_utc == decoded.last_ts_utc,
                                    OhlcvObservationModel.source_row_number
                                    < decoded.last_source_row_number,
                                ),
                            )
                        )
                elif effective_order == "session_date" and decoded.last_session_date is not None:
                    if direction == "asc":
                        stmt = stmt.where(
                            or_(
                                OhlcvObservationModel.session_date > decoded.last_session_date,
                                and_(
                                    OhlcvObservationModel.session_date
                                    == decoded.last_session_date,
                                    OhlcvObservationModel.source_row_number
                                    > decoded.last_source_row_number,
                                ),
                            )
                        )
                    else:
                        stmt = stmt.where(
                            or_(
                                OhlcvObservationModel.session_date < decoded.last_session_date,
                                and_(
                                    OhlcvObservationModel.session_date
                                    == decoded.last_session_date,
                                    OhlcvObservationModel.source_row_number
                                    < decoded.last_source_row_number,
                                ),
                            )
                        )

            if effective_order == "source_row":
                order_cols = (
                    (OhlcvObservationModel.source_row_number.asc(),)
                    if direction == "asc"
                    else (OhlcvObservationModel.source_row_number.desc(),)
                )
            elif effective_order == "ts_utc":
                order_cols = (
                    (
                        OhlcvObservationModel.ts_utc.asc(),
                        OhlcvObservationModel.source_row_number.asc(),
                    )
                    if direction == "asc"
                    else (
                        OhlcvObservationModel.ts_utc.desc(),
                        OhlcvObservationModel.source_row_number.desc(),
                    )
                )
            else:
                order_cols = (
                    (
                        OhlcvObservationModel.session_date.asc().nulls_last(),
                        OhlcvObservationModel.source_row_number.asc(),
                    )
                    if direction == "asc"
                    else (
                        OhlcvObservationModel.session_date.desc().nulls_last(),
                        OhlcvObservationModel.source_row_number.desc(),
                    )
                )

            rows = list(session.scalars(stmt.order_by(*order_cols).limit(limit + 1)).all())
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [
                ObservationDTO(
                    id=r.id,
                    dataset_id=r.dataset_id,
                    source_row_number=r.source_row_number,
                    ts_utc=r.ts_utc.astimezone(UTC) if r.ts_utc is not None else None,
                    session_date=r.session_date,
                    source_timestamp=r.source_timestamp,
                    source_tz=r.source_tz,
                    open=r.open,
                    high=r.high,
                    low=r.low,
                    close=r.close,
                    volume=r.volume,
                    volume_status=VolumeStatus(r.volume_status),
                    disposition=r.disposition,
                    issue_codes=list(r.issue_codes or ()),
                    revision_of=r.revision_of,
                )
                for r in page_rows
            ]
            next_cursor = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = encode_cursor(
                    scope_id=dataset_id,
                    order_by=effective_order,
                    direction=direction,
                    filter_hash=filter_hash,
                    last_source_row_number=last.source_row_number,
                    last_ts_utc=last.ts_utc,
                    last_session_date=last.session_date,
                )
            return ObservationPageDTO(
                dataset_id=dataset_id,
                mode=mode,
                order_by=effective_order,
                direction=direction,
                is_synthetic=ds.is_synthetic,
                synthetic_notice=SYNTHETIC_NOTICE if ds.is_synthetic else None,
                analytical_eligible=decision.analytical_eligible,
                items=items,
                next_cursor=next_cursor,
                limit=limit,
            )

    # --- Import-job lifecycle & append-only validation history ---

    def list_import_jobs(
        self,
        *,
        status: ImportJobStatus | None = None,
        provider_id: UUID | None = None,
        limit: int = 50,
    ) -> ImportJobPageDTO:
        bounded_limit = max(1, min(limit, MAX_DATASET_PAGE_LIMIT))
        with self._session_factory() as session:
            stmt = select(DataImportJobModel)
            if status is not None:
                stmt = stmt.where(DataImportJobModel.status == status.value)
            if provider_id is not None:
                stmt = stmt.where(DataImportJobModel.provider_id == provider_id)
            stmt = stmt.order_by(
                DataImportJobModel.created_at.desc(),
                DataImportJobModel.id.desc(),
            ).limit(bounded_limit)
            jobs = list(session.scalars(stmt).all())
            return ImportJobPageDTO(
                items=[
                    ImportJobDTO(
                        id=job.id,
                        dataset_id=job.dataset_id,
                        provider_id=job.provider_id,
                        status=ImportJobStatus(job.status),
                        file_name=job.file_name,
                        file_hash=job.file_hash,
                        rows_received=job.rows_received,
                        rows_accepted=job.rows_accepted,
                        rows_rejected=job.rows_rejected,
                        idempotency_key=job.idempotency_key,
                        retry_count=job.retry_count,
                        error_code=job.error_code,
                        error_message=job.error_message,
                        created_at=job.created_at.astimezone(UTC),
                        started_at=job.started_at.astimezone(UTC) if job.started_at else None,
                        completed_at=(
                            job.completed_at.astimezone(UTC) if job.completed_at else None
                        ),
                    )
                    for job in jobs
                ],
                limit=bounded_limit,
            )

    def get_import_job(self, job_id: UUID) -> ImportJobDTO:
        with self._session_factory() as session:
            job = ImportJobRepository(session).get_by_id(job_id)
            if job is None:
                raise ApiServiceError(
                    404, "IMPORT_JOB_NOT_FOUND", f"Import job {job_id} not found."
                )
            return ImportJobDTO(
                id=job.id,
                dataset_id=job.dataset_id,
                provider_id=job.provider_id,
                status=ImportJobStatus(job.status),
                file_name=job.file_name,
                file_hash=job.file_hash,
                rows_received=job.rows_received,
                rows_accepted=job.rows_accepted,
                rows_rejected=job.rows_rejected,
                idempotency_key=job.idempotency_key,
                retry_count=job.retry_count,
                error_code=job.error_code,
                error_message=job.error_message,
                created_at=job.created_at.astimezone(UTC),
                started_at=job.started_at.astimezone(UTC) if job.started_at else None,
                completed_at=job.completed_at.astimezone(UTC) if job.completed_at else None,
            )

    def get_validation_history(self, dataset_id: UUID) -> list[ValidationHistoryItemDTO]:
        with self._session_factory() as session:
            if DatasetRepository(session).get_by_id(dataset_id) is None:
                raise ApiServiceError(
                    404, "DATASET_NOT_FOUND", f"Dataset {dataset_id} not found."
                )
            results = ValidationRepository(session).list_history(dataset_id)
            return [
                ValidationHistoryItemDTO(
                    id=r.id,
                    dataset_id=r.dataset_id,
                    validator_version=r.validator_version,
                    outcome=ValidationOutcome(r.outcome),
                    critical_count=r.critical_count,
                    high_count=r.high_count,
                    medium_count=r.medium_count,
                    low_count=r.low_count,
                    checked_at=r.checked_at.astimezone(UTC),
                )
                for r in results
            ]

    # --- Instrument-scoped historical retrieval ---

    def get_instrument_observations(
        self,
        identifier: str,
        *,
        frequency: Frequency = Frequency.D1,
        mode: RetrievalMode = "eligible",
        start_utc: datetime | None = None,
        end_utc: datetime | None = None,
        session_date_start: date | None = None,
        session_date_end: date | None = None,
        order_by: OrderByField | None = None,
        direction: SortDirection = "asc",
        limit: int = 1_000,
        cursor: str | None = None,
    ) -> ObservationPageDTO:
        """Select the latest matching dataset for ``(instrument, frequency)`` & delegate."""
        entry = _require_registry_instrument(identifier)
        with self._session_factory() as session:
            stmt = (
                select(DatasetModel)
                .where(
                    DatasetModel.instrument_id == entry.id,
                    DatasetModel.frequency == frequency.value,
                )
                .order_by(DatasetModel.retrieved_at.desc(), DatasetModel.id.desc())
            )
            candidates = list(session.scalars(stmt).all())
            selected: DatasetModel | None = None
            if mode == "eligible":
                for ds in candidates:
                    _vr, _trunc, decision = _evaluate_dataset_state(session, ds)
                    if decision.analytical_eligible:
                        selected = ds
                        break
            elif candidates:
                selected = candidates[0]

        if selected is None:
            raise ApiServiceError(
                404,
                "DATASET_NOT_FOUND",
                f"No {mode} dataset found for instrument {entry.symbol!r} at frequency {frequency.value!r}.",
            )
        return self.get_observations(
            selected.id,
            mode=mode,
            start_utc=start_utc,
            end_utc=end_utc,
            session_date_start=session_date_start,
            session_date_end=session_date_end,
            order_by=order_by,
            direction=direction,
            limit=limit,
            cursor=cursor,
        )
