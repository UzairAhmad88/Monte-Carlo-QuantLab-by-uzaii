"""Thin FastAPI routes for Step 2.8 FX CSV Infrastructure."""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile

from quantlab.api.services.cursor import OrderByField, SortDirection
from quantlab.api.services.fx_api import FxApiService, FxRatePageDTO
from quantlab.api.services.market_data_api import ApiServiceError
from quantlab.api.services.market_data_api_schemas import (
    ImportDatasetResponse,
    RetrievalMode,
)
from quantlab.schemas import (
    BarConventionStatus,
    BarLabelConvention,
    Frequency,
    TemporalClass,
)

router = APIRouter(prefix="/fx", tags=["fx"])

_UPLOAD_CHUNK_BYTES = 1024 * 1024
_MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def get_fx_service() -> FxApiService:
    from quantlab.api.services.market_data_api_deps import build_default_fx_service

    return build_default_fx_service()


FxServiceDep = Annotated[FxApiService, Depends(get_fx_service)]


def _to_http_error(exc: ApiServiceError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"error_code": exc.error_code, "message": exc.message},
    )


@router.post("/upload", response_model=ImportDatasetResponse, status_code=201)
async def upload_fx_csv(
    service: FxServiceDep,
    file: Annotated[UploadFile, File(description="UTF-8 FX CSV file (max 10 MB).")],
    instrument_id: Annotated[UUID, Form()],
    temporal_class: Annotated[TemporalClass, Form()],
    base_currency_col: Annotated[str, Form()],
    quote_currency_col: Annotated[str, Form()],
    rate_col: Annotated[str, Form()],
    timestamp_col: Annotated[str, Form()],
    attestation_scope: Annotated[str, Form()],
    attestation_actor: Annotated[str, Form()],
    is_inverted_col: Annotated[str | None, Form()] = None,
    expected_base_currency: Annotated[str | None, Form()] = None,
    expected_quote_currency: Annotated[str | None, Form()] = None,
    frequency: Annotated[Frequency, Form()] = Frequency.D1,
    source_timezone: Annotated[str | None, Form()] = None,
    calendar_id: Annotated[str | None, Form()] = None,
    bar_label_convention: Annotated[BarLabelConvention, Form()] = BarLabelConvention.UNCONFIRMED,
    bar_convention_status: Annotated[BarConventionStatus, Form()] = BarConventionStatus.UNCONFIRMED,
    attestation_note: Annotated[str | None, Form()] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ImportDatasetResponse:
    """Multipart/form-data FX CSV upload (``rate = quote / base``; zero silent inversion)."""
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
                        "message": f"FX CSV upload exceeds maximum size of {_MAX_UPLOAD_BYTES} bytes.",
                    },
                )
            chunks.append(chunk)
    finally:
        await file.close()

    from quantlab.api.services.fx_api import FxCsvColumnMapping

    try:
        return service.import_fx_csv_bytes(
            raw_bytes=b"".join(chunks),
            file_name=file.filename or "fx_upload.csv",
            instrument_id=instrument_id,
            temporal_class=temporal_class,
            column_mapping=FxCsvColumnMapping(
                base_currency=base_currency_col,
                quote_currency=quote_currency_col,
                rate=rate_col,
                timestamp=timestamp_col,
                is_inverted=is_inverted_col,
            ),
            attestation_scope=attestation_scope,
            attestation_actor=attestation_actor,
            expected_base_currency=expected_base_currency,
            expected_quote_currency=expected_quote_currency,
            frequency=frequency,
            source_timezone=source_timezone,
            calendar_id=calendar_id,
            bar_label_convention=bar_label_convention,
            bar_convention_status=bar_convention_status,
            attestation_note=attestation_note,
            idempotency_key=idempotency_key,
        )
    except ApiServiceError as exc:
        raise _to_http_error(exc) from exc


@router.get("/rates", response_model=FxRatePageDTO)
def list_fx_rates(
    dataset_id: Annotated[UUID, Query()],
    service: FxServiceDep,
    base_currency: Annotated[str | None, Query()] = None,
    quote_currency: Annotated[str | None, Query()] = None,
    mode: Annotated[RetrievalMode, Query()] = "eligible",
    start_utc: Annotated[datetime | None, Query()] = None,
    end_utc: Annotated[datetime | None, Query()] = None,
    session_date_start: Annotated[date | None, Query()] = None,
    session_date_end: Annotated[date | None, Query()] = None,
    order_by: Annotated[OrderByField | None, Query()] = None,
    direction: Annotated[SortDirection, Query()] = "asc",
    limit: Annotated[int, Query(ge=1, le=5_000)] = 1_000,
    cursor: Annotated[str | None, Query()] = None,
) -> FxRatePageDTO:
    """Retrieve cursor-paginated FX rates (explicit direction; never silently inverted)."""
    try:
        return service.get_fx_rates(
            dataset_id,
            base_currency=base_currency,
            quote_currency=quote_currency,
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
