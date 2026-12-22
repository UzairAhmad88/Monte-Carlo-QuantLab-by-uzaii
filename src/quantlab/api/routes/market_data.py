"""Thin FastAPI routes for Phase 2 Step 2.7 Market Data API.

All business logic lives in ``MarketDataApiService``. Routes never import ORM
models, repositories, providers, or ``quantlab.engine`` (ADR-007 / ADR-014).
"""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile

from quantlab.api.services.cursor import OrderByField, SortDirection
from quantlab.api.services.market_data_api import ApiServiceError, MarketDataApiService
from quantlab.api.services.market_data_api_schemas import (
    CsvImportRequest,
    DatasetDetailDTO,
    DatasetPageDTO,
    ImportDatasetResponse,
    ImportJobDTO,
    ImportJobPageDTO,
    ObservationPageDTO,
    QualityReportDTO,
    RetrievalMode,
    SyntheticDatasetApiRequest,
    ValidationHistoryItemDTO,
)
from quantlab.schemas import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    ImportJobStatus,
    TemporalClass,
)

router = APIRouter(prefix="/datasets", tags=["market-data"])
import_jobs_router = APIRouter(prefix="/import-jobs", tags=["market-data"])
instrument_obs_router = APIRouter(prefix="/instruments", tags=["market-data"])

_UPLOAD_CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming read chunks
_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # Matches CsvMarketDataProvider DEFAULT_MAX_FILE_BYTES


def get_market_data_service() -> MarketDataApiService:
    """Lazily resolve the default DB-backed service without creating an engine on import."""
    from quantlab.api.services.market_data_api_deps import build_default_market_data_service

    return build_default_market_data_service()


ServiceDep = Annotated[MarketDataApiService, Depends(get_market_data_service)]


def _to_http_error(exc: ApiServiceError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"error_code": exc.error_code, "message": exc.message},
    )


@router.post("/csv/upload", response_model=ImportDatasetResponse, status_code=201)
async def upload_csv_dataset(
    service: ServiceDep,
    file: Annotated[UploadFile, File(description="UTF-8 CSV file (max 10 MB).")],
    instrument: Annotated[str, Form()],
    temporal_class: Annotated[TemporalClass, Form()],
    timestamp_col: Annotated[str, Form()],
    open_col: Annotated[str, Form()],
    high_col: Annotated[str, Form()],
    low_col: Annotated[str, Form()],
    close_col: Annotated[str, Form()],
    attestation_scope: Annotated[str, Form()],
    attestation_actor: Annotated[str, Form()],
    volume_col: Annotated[str | None, Form()] = None,
    frequency: Annotated[Frequency, Form()] = Frequency.D1,
    adjustment_method: Annotated[AdjustmentMethod, Form()] = AdjustmentMethod.RAW,
    source_timezone: Annotated[str | None, Form()] = None,
    calendar_id: Annotated[str | None, Form()] = None,
    bar_label_convention: Annotated[BarLabelConvention, Form()] = BarLabelConvention.UNCONFIRMED,
    bar_convention_status: Annotated[BarConventionStatus, Form()] = BarConventionStatus.UNCONFIRMED,
    attestation_note: Annotated[str | None, Form()] = None,
    parent_dataset_id: Annotated[UUID | None, Form()] = None,
    version_number: Annotated[int, Form(ge=1)] = 1,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ImportDatasetResponse:
    """Genuine multipart/form-data CSV upload with bounded streaming read."""
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            chunk = await file.read(_UPLOAD_CHUNK_BYTES)
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail={
                        "error_code": "PAYLOAD_TOO_LARGE",
                        "message": f"CSV upload exceeds maximum size of {_MAX_UPLOAD_BYTES} bytes.",
                    },
                )
            chunks.append(chunk)
    finally:
        await file.close()

    from quantlab.api.services.market_data_api import CsvColumnMapping

    try:
        return service.import_csv_bytes(
            raw_bytes=b"".join(chunks),
            instrument=instrument,
            file_name=file.filename or "upload.csv",
            temporal_class=temporal_class,
            frequency=frequency,
            adjustment_method=adjustment_method,
            source_timezone=source_timezone,
            calendar_id=calendar_id,
            bar_label_convention=bar_label_convention,
            bar_convention_status=bar_convention_status,
            column_mapping=CsvColumnMapping(
                timestamp=timestamp_col,
                open=open_col,
                high=high_col,
                low=low_col,
                close=close_col,
                volume=volume_col,
            ),
            attestation_scope=attestation_scope,
            attestation_actor=attestation_actor,
            attestation_note=attestation_note,
            parent_dataset_id=parent_dataset_id,
            version_number=version_number,
            idempotency_key=idempotency_key,
        )
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.post("/csv/import", response_model=ImportDatasetResponse, status_code=201)
def import_csv_dataset(
    payload: CsvImportRequest,
    service: ServiceDep,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ImportDatasetResponse:
    """Import, validate, and persist a user-uploaded CSV dataset."""
    try:
        return service.import_csv(payload, idempotency_key=idempotency_key)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.post("/synthetic", response_model=ImportDatasetResponse, status_code=201)
def create_synthetic_dataset(
    payload: SyntheticDatasetApiRequest,
    service: ServiceDep,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ImportDatasetResponse:
    """Generate, validate, and persist a deterministic synthetic dataset."""
    try:
        return service.generate_synthetic(payload, idempotency_key=idempotency_key)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("", response_model=DatasetPageDTO)
def list_datasets(
    service: ServiceDep,
    instrument_id: Annotated[UUID | None, Query()] = None,
    frequency: Annotated[Frequency | None, Query()] = None,
    data_origin: Annotated[DataOrigin | None, Query()] = None,
    temporal_class: Annotated[TemporalClass | None, Query()] = None,
    is_synthetic: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> DatasetPageDTO:
    """List immutable datasets with metadata filters."""
    try:
        return service.list_datasets(
            instrument_id=instrument_id,
            frequency=frequency,
            data_origin=data_origin,
            temporal_class=temporal_class,
            is_synthetic=is_synthetic,
            limit=limit,
        )
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("/{dataset_id}", response_model=DatasetDetailDTO)
def get_dataset_detail(
    dataset_id: UUID,
    service: ServiceDep,
) -> DatasetDetailDTO:
    """Retrieve immutable dataset metadata, provenance, and derived eligibility."""
    try:
        return service.get_dataset(dataset_id)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("/{dataset_id}/quality-report", response_model=QualityReportDTO)
def get_dataset_quality_report(
    dataset_id: UUID,
    service: ServiceDep,
) -> QualityReportDTO:
    """Retrieve latest append-only validation result, summary, and quality issues."""
    try:
        return service.get_quality_report(dataset_id)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("/{dataset_id}/validation-history", response_model=list[ValidationHistoryItemDTO])
def get_dataset_validation_history(
    dataset_id: UUID,
    service: ServiceDep,
) -> list[ValidationHistoryItemDTO]:
    """Retrieve append-only validation run history for a dataset."""
    try:
        return service.get_validation_history(dataset_id)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("/{dataset_id}/observations", response_model=ObservationPageDTO)
def get_dataset_observations(
    dataset_id: UUID,
    service: ServiceDep,
    mode: Annotated[RetrievalMode, Query()] = "eligible",
    start_utc: Annotated[datetime | None, Query()] = None,
    end_utc: Annotated[datetime | None, Query()] = None,
    session_date_start: Annotated[date | None, Query()] = None,
    session_date_end: Annotated[date | None, Query()] = None,
    order_by: Annotated[OrderByField | None, Query()] = None,
    direction: Annotated[SortDirection, Query()] = "asc",
    limit: Annotated[int, Query(ge=1, le=5_000)] = 1_000,
    cursor: Annotated[str | None, Query()] = None,
) -> ObservationPageDTO:
    """Retrieve cursor-paginated OHLCV observations in eligible, validated, or raw mode."""
    try:
        return service.get_observations(
            dataset_id,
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
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@import_jobs_router.get("", response_model=ImportJobPageDTO)
def list_import_jobs(
    service: ServiceDep,
    status: Annotated[ImportJobStatus | None, Query()] = None,
    provider_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ImportJobPageDTO:
    """List DataImportJob records with bounded pagination and status/provider filters."""
    try:
        return service.list_import_jobs(
            status=status,
            provider_id=provider_id,
            limit=limit,
        )
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@import_jobs_router.get("/{job_id}", response_model=ImportJobDTO)
def get_import_job_status(
    job_id: UUID,
    service: ServiceDep,
) -> ImportJobDTO:
    """Retrieve controlled-mutable DataImportJob status and lifecycle metadata."""
    try:
        return service.get_import_job(job_id)
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@instrument_obs_router.get("/{identifier}/observations", response_model=ObservationPageDTO)
def get_instrument_observations(
    identifier: str,
    service: ServiceDep,
    frequency: Annotated[Frequency, Query()] = Frequency.D1,
    mode: Annotated[RetrievalMode, Query()] = "eligible",
    start_utc: Annotated[datetime | None, Query()] = None,
    end_utc: Annotated[datetime | None, Query()] = None,
    session_date_start: Annotated[date | None, Query()] = None,
    session_date_end: Annotated[date | None, Query()] = None,
    order_by: Annotated[OrderByField | None, Query()] = None,
    direction: Annotated[SortDirection, Query()] = "asc",
    limit: Annotated[int, Query(ge=1, le=5_000)] = 1_000,
    cursor: Annotated[str | None, Query()] = None,
) -> ObservationPageDTO:
    """Instrument-scoped historical OHLCV retrieval delegating to the latest matching dataset."""
    try:
        return service.get_instrument_observations(
            identifier,
            frequency=frequency,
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
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc
