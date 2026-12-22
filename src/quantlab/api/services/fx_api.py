"""Step 2.8 FX CSV persistence & retrieval orchestration service.

Reuses Step 2.6 repositories, 3-transaction workflow, ``session.flush()``
parent-before-dependent ordering, 5-gate eligibility, and deterministic cursor
pagination. Zero silent rate inversion or timestamp fabrication.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, sessionmaker

from quantlab.api.db.mappers import (
    dataset_to_orm,
    provenance_to_orm,
    validation_result_to_orm,
)
from quantlab.api.db.models import (
    CurrencyPairModel,
    FxRateModel,
    ValidationRunSummaryModel,
)
from quantlab.api.db.repositories import (
    DatasetRepository,
    FxRepository,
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
from quantlab.api.services.market_data_api import (
    MAX_OBSERVATION_PAGE_LIMIT,
    ApiServiceError,
    _evaluate_dataset_state,
)
from quantlab.api.services.market_data_api_schemas import (
    ImportDatasetResponse,
    RetrievalMode,
)
from quantlab.api.services.market_data_persistence import (
    ImportJobConflictError,
    MarketDataPersistenceService,
    _terminal_status_for_outcome,
)
from quantlab.market_data.providers.csv_provider import (
    DEFAULT_MAX_FILE_BYTES,
    CsvRightsAttestation,
)
from quantlab.market_data.providers.errors import (
    InvalidSourceMetadataError,
    MalformedResponseError,
)
from quantlab.market_data.providers.fx_csv import (
    FxCsvColumnMapping,
    FxCsvIngestionRequest,
    parse_and_validate_fx_csv,
)
from quantlab.schemas import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Dataset,
    Frequency,
    ProvenanceRecord,
    TemporalClass,
    ValidationOutcome,
)


class FxRateDTO(BaseModel):
    """Public FX observation DTO (preserves nullable ``ts_utc`` & ``session_date``)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    dataset_id: UUID
    base_currency: str
    quote_currency: str
    source_row_number: int
    ts_utc: datetime | None = None
    session_date: date | None = None
    source_timestamp: str
    source_tz: str | None = None
    rate: Decimal
    is_inverted: bool
    disposition: str
    issue_codes: list[str]


class FxRatePageDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    mode: RetrievalMode
    order_by: OrderByField
    direction: SortDirection
    analytical_eligible: bool
    items: list[FxRateDTO]
    next_cursor: str | None = None
    limit: int


class FxApiService:
    """Orchestrates FX CSV ingestion and deterministic FX rate retrieval."""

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

    def import_fx_csv_bytes(
        self,
        *,
        raw_bytes: bytes,
        file_name: str,
        instrument_id: UUID,
        temporal_class: TemporalClass,
        column_mapping: FxCsvColumnMapping,
        attestation_scope: str,
        attestation_actor: str,
        expected_base_currency: str | None = None,
        expected_quote_currency: str | None = None,
        frequency: Frequency = Frequency.D1,
        source_timezone: str | None = None,
        calendar_id: str | None = None,
        bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED,
        bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED,
        attestation_note: str | None = None,
        idempotency_key: str | None = None,
    ) -> ImportDatasetResponse:
        if temporal_class == TemporalClass.NOT_APPLICABLE:
            raise ApiServiceError(
                422,
                "INVALID_TEMPORAL_CLASS",
                "User-uploaded FX CSV requires explicit temporal_class ('historical', 'delayed', or 'live').",
            )
        if len(raw_bytes) == 0:
            raise ApiServiceError(422, "EMPTY_CSV", "Uploaded FX CSV payload is empty.")
        if len(raw_bytes) > DEFAULT_MAX_FILE_BYTES:
            raise ApiServiceError(
                413,
                "PAYLOAD_TOO_LARGE",
                f"FX CSV exceeds maximum size of {DEFAULT_MAX_FILE_BYTES} bytes.",
            )

        now = datetime.now(UTC)
        try:
            attestation = CsvRightsAttestation(
                scope=attestation_scope,
                actor=attestation_actor,
                note=attestation_note,
                attested_at=now,
            )
            report = parse_and_validate_fx_csv(
                FxCsvIngestionRequest(
                    raw_bytes=raw_bytes,
                    file_name=file_name,
                    column_mapping=column_mapping,
                    rights_attestation=attestation,
                    expected_base_currency=expected_base_currency,
                    expected_quote_currency=expected_quote_currency,
                    frequency=frequency,
                    source_timezone=source_timezone,
                    calendar_id=calendar_id,
                    bar_label_convention=bar_label_convention,
                    bar_convention_status=bar_convention_status,
                    retrieved_at=now,
                )
            )
        except (InvalidSourceMetadataError, MalformedResponseError, ValueError) as exc:
            raise ApiServiceError(422, "INVALID_FX_CSV", str(exc)) from exc

        provider_id = self._resolve_provider_id("user_csv")
        reg = self._persistence.register_import_job(
            provider_id=provider_id,
            file_name=report.file_name,
            file_hash=report.file_sha256,
            idempotency_key=idempotency_key,
        )
        if reg.already_existed:
            return ImportDatasetResponse(
                job_id=reg.job_id,
                already_existed=True,
                job_status=reg.status,
                dataset_id=reg.dataset_id,
                instrument_symbol="FX",
            )

        dataset_id = report.dataset_id
        quote_ccy = (
            expected_quote_currency.strip().upper()
            if expected_quote_currency
            else (report.records[0].quote_currency if report.records else "USD")
        )
        dataset = Dataset(
            id=dataset_id,
            parent_dataset_id=None,
            version_number=1,
            instrument_id=instrument_id,
            provider_id=provider_id,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            frequency=frequency,
            adjustment_method=AdjustmentMethod.RAW,
            quote_currency=quote_ccy,
            effective_source_timezone=source_timezone or "UTC",
            effective_calendar_id=calendar_id or "FX",
            effective_bar_label_convention=bar_label_convention,
            effective_bar_convention_status=report.effective_bar_convention_status,
            content_hash=report.file_sha256,
            retrieved_at=now,
        )
        provenance = ProvenanceRecord(
            id=uuid4(),
            dataset_id=dataset_id,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            provider_id=provider_id,
            source_reference=f"upload:{report.file_name}",
            rights_attested_at=now,
            rights_attestation_scope=attestation_scope,
            rights_attestation_actor=attestation_actor,
            rights_attestation_note=attestation_note,
            content_hash=report.file_sha256,
            created_at=now,
        )
        terminal_status = _terminal_status_for_outcome(report.validation_result.outcome)
        informational_count = max(
            0,
            report.total_issue_count
            - (
                report.validation_result.critical_count
                + report.validation_result.high_count
                + report.validation_result.medium_count
                + report.validation_result.low_count
            ),
        )

        # Atomic Tx 2: parent Dataset & ValidationResult flushed before dependents
        try:
            with self._session_factory() as session, session.begin():
                job_repo = ImportJobRepository(session)
                claim_now = self._persistence._clock()
                if claim_now.tzinfo is None:
                    claim_now = claim_now.replace(tzinfo=UTC)
                if not job_repo.try_claim(reg.job_id, now_utc=claim_now):
                    raise ImportJobConflictError(f"Import job {reg.job_id} could not be claimed.")

                ds_repo = DatasetRepository(session)
                ds_repo.add_dataset(dataset_to_orm(dataset))
                session.flush()
                ds_repo.add_provenance(provenance_to_orm(provenance))

                fx_repo = FxRepository(session)
                pair_cache: dict[tuple[str, str], UUID] = {}
                fx_rows: list[dict[str, object]] = []
                for rec in report.records:
                    if rec.rate is None or not rec.base_currency or not rec.quote_currency:
                        continue
                    if rec.base_currency == rec.quote_currency:
                        continue
                    key = (rec.base_currency, rec.quote_currency)
                    if key not in pair_cache:
                        existing = fx_repo.get_pair(*key)
                        if existing is None:
                            new_pair = CurrencyPairModel(
                                id=uuid4(),
                                base_currency=key[0],
                                quote_currency=key[1],
                            )
                            fx_repo.add_pair(new_pair)
                            session.flush()
                            pair_cache[key] = new_pair.id
                        else:
                            pair_cache[key] = existing.id
                    fx_rows.append(
                        {
                            "id": rec.id,
                            "dataset_id": dataset_id,
                            "currency_pair_id": pair_cache[key],
                            "source_row_number": rec.source_row_number,
                            "ts_utc": rec.ts_utc,
                            "session_date": rec.session_date,
                            "source_timestamp": rec.source_timestamp,
                            "source_tz": rec.source_tz,
                            "rate": rec.rate,
                            "is_inverted": rec.is_inverted,
                            "disposition": rec.disposition,
                            "issue_codes": list(rec.issue_codes),
                        }
                    )
                fx_count = fx_repo.bulk_insert_rates(fx_rows)

                val_repo = ValidationRepository(session)
                val_repo.add_result(validation_result_to_orm(report.validation_result))
                session.flush()
                val_repo.add_summary(
                    ValidationRunSummaryModel(
                        validation_result_id=report.validation_result.id,
                        dataset_id=dataset_id,
                        normalization_version=report.normalization_version,
                        informational_count=informational_count,
                        issues_truncated=report.issues_truncated,
                        total_issue_count=report.total_issue_count,
                        accepted_count=report.accepted_count,
                        warning_count=report.warning_count,
                        quarantined_count=report.quarantined_count,
                        rejected_count=report.rejected_count,
                        effective_bar_convention_status=(
                            report.effective_bar_convention_status.value
                        ),
                    )
                )
                val_repo.bulk_insert_issues(
                    [
                        {
                            "id": i.id,
                            "validation_result_id": i.validation_result_id,
                            "severity": i.severity.value,
                            "rule_code": i.rule_code,
                            "row_number": i.row_number,
                            "field_name": i.field_name,
                            "message": i.message,
                            "raw_value": i.raw_value,
                        }
                        for i in report.issues
                    ]
                )
                raw_completed = self._persistence._clock()
                if raw_completed.tzinfo is None:
                    raw_completed = raw_completed.replace(tzinfo=UTC)
                # Ensure completed_at never precedes started_at/created_at even under minor clock jitter.
                completed_at = max(raw_completed, claim_now)
                job_repo.finalize_with_dataset(
                    reg.job_id,
                    dataset_id=dataset_id,
                    terminal_status=terminal_status,
                    rows_received=len(report.records),
                    rows_accepted=report.accepted_count + report.warning_count,
                    rows_rejected=report.rejected_count,
                    completed_at=completed_at,
                )
        except ImportJobConflictError as exc:
            raise ApiServiceError(409, "IMPORT_CONFLICT", str(exc)) from exc
        except Exception as exc:
            self._persistence._record_failure_tx3(
                job_id=reg.job_id,
                error_code="FX_PERSISTENCE_ERROR",
                error_message=f"{type(exc).__name__}: {exc}"[:512],
            )
            raise ApiServiceError(500, "PERSISTENCE_FAILED", "FX dataset persistence failed.") from exc

        return ImportDatasetResponse(
            job_id=reg.job_id,
            already_existed=False,
            job_status=terminal_status,
            dataset_id=dataset_id,
            instrument_symbol="FX",
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal_class,
            is_synthetic=False,
            validation_result_id=report.validation_result.id,
            validation_outcome=report.validation_result.outcome,
            observations_persisted=fx_count,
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

    def get_fx_rates(
        self,
        dataset_id: UUID,
        *,
        base_currency: str | None = None,
        quote_currency: str | None = None,
        mode: RetrievalMode = "eligible",
        start_utc: datetime | None = None,
        end_utc: datetime | None = None,
        session_date_start: date | None = None,
        session_date_end: date | None = None,
        order_by: OrderByField | None = None,
        direction: SortDirection = "asc",
        limit: int = 1_000,
        cursor: str | None = None,
    ) -> FxRatePageDTO:
        if limit < 1 or limit > MAX_OBSERVATION_PAGE_LIMIT:
            raise ApiServiceError(
                422, "INVALID_LIMIT", f"limit must be within [1, {MAX_OBSERVATION_PAGE_LIMIT}]."
            )
        norm_base = base_currency.strip().upper() if base_currency else None
        norm_quote = quote_currency.strip().upper() if quote_currency else None

        with self._session_factory() as session:
            ds = DatasetRepository(session).get_by_id(dataset_id)
            if ds is None:
                raise ApiServiceError(404, "DATASET_NOT_FOUND", f"Dataset {dataset_id} not found.")
            _vr, _trunc, decision = _evaluate_dataset_state(session, ds)
            effective_order: OrderByField = order_by or (
                "ts_utc"
                if ds.effective_bar_convention_status == BarConventionStatus.CONFIRMED.value
                else "source_row"
            )
            filter_hash = compute_filter_hash(
                {
                    "mode": mode,
                    "base": norm_base,
                    "quote": norm_quote,
                    "start_utc": start_utc.astimezone(UTC).isoformat() if start_utc else None,
                    "end_utc": end_utc.astimezone(UTC).isoformat() if end_utc else None,
                    "s_start": session_date_start.isoformat() if session_date_start else None,
                    "s_end": session_date_end.isoformat() if session_date_end else None,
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
                return FxRatePageDTO(
                    dataset_id=dataset_id,
                    mode=mode,
                    order_by=effective_order,
                    direction=direction,
                    analytical_eligible=False,
                    items=[],
                    next_cursor=None,
                    limit=limit,
                )

            if effective_order == "ts_utc":
                has_null_ts = session.scalar(
                    select(FxRateModel.id)
                    .where(FxRateModel.dataset_id == dataset_id, FxRateModel.ts_utc.is_(None))
                    .limit(1)
                )
                if has_null_ts is not None:
                    raise ApiServiceError(
                        422,
                        "NULL_TIMESTAMP_ORDERING_NOT_ALLOWED",
                        "order_by='ts_utc' is disallowed when FX dataset contains NULL ts_utc.",
                    )

            stmt = (
                select(FxRateModel, CurrencyPairModel.base_currency, CurrencyPairModel.quote_currency)
                .join(CurrencyPairModel, CurrencyPairModel.id == FxRateModel.currency_pair_id)
                .where(FxRateModel.dataset_id == dataset_id)
            )
            if norm_base is not None:
                stmt = stmt.where(CurrencyPairModel.base_currency == norm_base)
            if norm_quote is not None:
                stmt = stmt.where(CurrencyPairModel.quote_currency == norm_quote)
            if mode == "eligible":
                stmt = stmt.where(FxRateModel.disposition.in_(("accepted", "warning")))
            if start_utc is not None:
                stmt = stmt.where(FxRateModel.ts_utc >= start_utc)
            if end_utc is not None:
                stmt = stmt.where(FxRateModel.ts_utc <= end_utc)
            if session_date_start is not None:
                stmt = stmt.where(FxRateModel.session_date >= session_date_start)
            if session_date_end is not None:
                stmt = stmt.where(FxRateModel.session_date <= session_date_end)

            if decoded is not None:
                if effective_order == "source_row":
                    stmt = stmt.where(
                        FxRateModel.source_row_number > decoded.last_source_row_number
                        if direction == "asc"
                        else FxRateModel.source_row_number < decoded.last_source_row_number
                    )
                elif effective_order == "ts_utc" and decoded.last_ts_utc is not None:
                    if direction == "asc":
                        stmt = stmt.where(
                            or_(
                                FxRateModel.ts_utc > decoded.last_ts_utc,
                                and_(
                                    FxRateModel.ts_utc == decoded.last_ts_utc,
                                    FxRateModel.source_row_number > decoded.last_source_row_number,
                                ),
                            )
                        )
                    else:
                        stmt = stmt.where(
                            or_(
                                FxRateModel.ts_utc < decoded.last_ts_utc,
                                and_(
                                    FxRateModel.ts_utc == decoded.last_ts_utc,
                                    FxRateModel.source_row_number < decoded.last_source_row_number,
                                ),
                            )
                        )
                elif effective_order == "session_date" and decoded.last_session_date is not None:
                    if direction == "asc":
                        stmt = stmt.where(
                            or_(
                                FxRateModel.session_date > decoded.last_session_date,
                                and_(
                                    FxRateModel.session_date == decoded.last_session_date,
                                    FxRateModel.source_row_number > decoded.last_source_row_number,
                                ),
                            )
                        )
                    else:
                        stmt = stmt.where(
                            or_(
                                FxRateModel.session_date < decoded.last_session_date,
                                and_(
                                    FxRateModel.session_date == decoded.last_session_date,
                                    FxRateModel.source_row_number < decoded.last_source_row_number,
                                ),
                            )
                        )

            if effective_order == "source_row":
                order_cols = (
                    (FxRateModel.source_row_number.asc(),)
                    if direction == "asc"
                    else (FxRateModel.source_row_number.desc(),)
                )
            elif effective_order == "ts_utc":
                order_cols = (
                    (FxRateModel.ts_utc.asc(), FxRateModel.source_row_number.asc())
                    if direction == "asc"
                    else (FxRateModel.ts_utc.desc(), FxRateModel.source_row_number.desc())
                )
            else:
                order_cols = (
                    (
                        FxRateModel.session_date.asc().nulls_last(),
                        FxRateModel.source_row_number.asc(),
                    )
                    if direction == "asc"
                    else (
                        FxRateModel.session_date.desc().nulls_last(),
                        FxRateModel.source_row_number.desc(),
                    )
                )

            rows = list(session.execute(stmt.order_by(*order_cols).limit(limit + 1)).all())
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [
                FxRateDTO(
                    id=m.id,
                    dataset_id=m.dataset_id,
                    base_currency=bc,
                    quote_currency=qc,
                    source_row_number=m.source_row_number,
                    ts_utc=m.ts_utc.astimezone(UTC) if m.ts_utc is not None else None,
                    session_date=m.session_date,
                    source_timestamp=m.source_timestamp,
                    source_tz=m.source_tz,
                    rate=m.rate,
                    is_inverted=m.is_inverted,
                    disposition=m.disposition,
                    issue_codes=list(m.issue_codes or ()),
                )
                for m, bc, qc in page_rows
            ]
            next_cursor = None
            if has_more and page_rows:
                last_m = page_rows[-1][0]
                next_cursor = encode_cursor(
                    scope_id=dataset_id,
                    order_by=effective_order,
                    direction=direction,
                    filter_hash=filter_hash,
                    last_source_row_number=last_m.source_row_number,
                    last_ts_utc=last_m.ts_utc,
                    last_session_date=last_m.session_date,
                )
            return FxRatePageDTO(
                dataset_id=dataset_id,
                mode=mode,
                order_by=effective_order,
                direction=direction,
                analytical_eligible=decision.analytical_eligible,
                items=items,
                next_cursor=next_cursor,
                limit=limit,
            )
