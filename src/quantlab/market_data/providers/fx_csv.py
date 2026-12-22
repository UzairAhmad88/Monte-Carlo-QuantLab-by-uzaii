"""Provider-independent FX CSV parsing, normalization & quality engine (Step 2.8).

Reuses Step 2.3 CSV security/decoding helpers and Step 2.5 exact-Decimal /
timestamp / daily-bar / IssueCollector primitives — zero duplicated logic,
zero binary float intermediaries, zero silent inversion or repair.

Convention (ADR-004 / Step 2.1): ``rate = quote_currency / base_currency``
(e.g., ``USD/PKR = 280.00`` means 1 USD = 280.00 PKR).
"""

import csv
import io
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from quantlab.market_data.normalization.daily import normalize_daily_date_only_bar
from quantlab.market_data.normalization.decimal_parser import parse_exact_decimal
from quantlab.market_data.normalization.quality_validator import (
    MAX_ISSUES_RECORDED,
    VALIDATOR_VERSION,
    IssueCollector,
)
from quantlab.market_data.normalization.timestamps import parse_full_timestamp
from quantlab.market_data.providers.csv_provider import (
    ALLOWED_DELIMITERS,
    DEFAULT_MAX_CELL_LENGTH,
    DEFAULT_MAX_COLUMNS,
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    CsvRightsAttestation,
    compute_raw_sha256,
    decode_csv_bytes,
    normalize_header_name,
    sanitize_filename,
)
from quantlab.market_data.providers.errors import MalformedResponseError
from quantlab.schemas import (
    BarConventionStatus,
    BarLabelConvention,
    DataQualityIssue,
    Frequency,
    QualitySeverity,
    ValidationResult,
)

_CURRENCY_RE = re.compile(r"^[A-Z]{3,10}$")
FxDisposition = Literal["accepted", "warning", "quarantined", "rejected"]


class FxCsvColumnMapping(BaseModel):
    """Explicit column-name mapping for user-uploaded FX CSV files."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    base_currency: str = Field(min_length=1)
    quote_currency: str = Field(min_length=1)
    rate: str = Field(min_length=1)
    timestamp: str = Field(min_length=1)
    is_inverted: str | None = None


class FxCsvIngestionRequest(BaseModel):
    """Validated FX CSV ingestion input (preserves rights attestation)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    raw_bytes: bytes
    file_name: str = Field(default="fx_upload.csv", min_length=1)
    delimiter: str = ","
    column_mapping: FxCsvColumnMapping
    rights_attestation: CsvRightsAttestation
    expected_base_currency: str | None = None
    expected_quote_currency: str | None = None
    frequency: Frequency = Frequency.D1
    source_timezone: str | None = None
    calendar_id: str | None = None
    bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED
    bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED
    retrieved_at: datetime | None = None
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES
    max_rows: int = DEFAULT_MAX_ROWS
    max_columns: int = DEFAULT_MAX_COLUMNS
    max_cell_length: int = DEFAULT_MAX_CELL_LENGTH


class NormalizedFxRecord(BaseModel):
    """Single parsed & validated FX rate observation (raw source preserved)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    source_row_number: int
    base_currency: str
    quote_currency: str
    ts_utc: datetime | None = None
    session_date: date | None = None
    source_timestamp: str
    source_tz: str | None = None
    rate: Decimal | None = None
    is_inverted: bool = False
    disposition: FxDisposition
    issue_codes: tuple[str, ...] = ()
    raw_row: dict[str, str] = Field(default_factory=dict)


class FxNormalizationReport(BaseModel):
    """Immutable Stage 2-4 output for one FX CSV upload."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    dataset_id: UUID
    file_name: str
    file_sha256: str
    original_headers: tuple[str, ...]
    validation_result: ValidationResult
    issues: tuple[DataQualityIssue, ...]
    issues_truncated: bool
    total_issue_count: int
    records: tuple[NormalizedFxRecord, ...]
    accepted_count: int
    warning_count: int
    quarantined_count: int
    rejected_count: int
    effective_bar_convention_status: BarConventionStatus
    normalization_version: str = VALIDATOR_VERSION


def _disposition_from_severities(severities: list[QualitySeverity]) -> FxDisposition:
    if QualitySeverity.CRITICAL in severities:
        return "rejected"
    if QualitySeverity.HIGH in severities:
        return "quarantined"
    if any(
        s in (QualitySeverity.MEDIUM, QualitySeverity.LOW, QualitySeverity.INFORMATIONAL)
        for s in severities
    ):
        return "warning"
    return "accepted"


def _parse_bool_flag(raw: str | None) -> tuple[bool, str | None]:
    if raw is None or not raw.strip():
        return False, None
    norm = raw.strip().lower()
    if norm in ("true", "1", "yes"):
        return True, None
    if norm in ("false", "0", "no"):
        return False, None
    return False, f"Invalid boolean flag for is_inverted: {raw!r}."


def parse_and_validate_fx_csv(
    req: FxCsvIngestionRequest,
    *,
    dataset_id: UUID | None = None,
    validator_version: str = VALIDATOR_VERSION,
    max_issues_recorded: int = MAX_ISSUES_RECORDED,
) -> FxNormalizationReport:
    """Parse, normalize, and validate an untrusted FX CSV upload without repair."""
    if req.delimiter not in ALLOWED_DELIMITERS:
        raise MalformedResponseError(
            f"Unsupported CSV delimiter {req.delimiter!r}.", provider_code="user_csv"
        )
    if len(req.raw_bytes) == 0:
        raise MalformedResponseError("FX CSV payload is empty.", provider_code="user_csv")
    if len(req.raw_bytes) > req.max_file_bytes:
        raise MalformedResponseError(
            f"FX CSV exceeds max_file_bytes ({req.max_file_bytes}).", provider_code="user_csv"
        )

    file_sha256 = compute_raw_sha256(req.raw_bytes)
    safe_name = sanitize_filename(req.file_name)
    text_content, _had_bom = decode_csv_bytes(req.raw_bytes)

    reader = csv.reader(io.StringIO(text_content, newline=""), delimiter=req.delimiter)
    try:
        headers = next(reader)
    except StopIteration as exc:
        raise MalformedResponseError(
            "FX CSV contains no header row.", provider_code="user_csv"
        ) from exc

    if len(headers) > req.max_columns:
        raise MalformedResponseError(
            f"FX CSV header exceeds max_columns ({req.max_columns}).", provider_code="user_csv"
        )

    header_index: dict[str, int] = {}
    for idx, name in enumerate(headers):
        norm = normalize_header_name(name)
        if norm in header_index:
            raise MalformedResponseError(
                f"Duplicate CSV header column: {name!r}.", provider_code="user_csv"
            )
        header_index[norm] = idx

    def _req_col(col_name: str, label: str) -> int:
        idx = header_index.get(normalize_header_name(col_name))
        if idx is None:
            raise MalformedResponseError(
                f"Missing required {label} column: {col_name!r}.", provider_code="user_csv"
            )
        return idx

    base_idx = _req_col(req.column_mapping.base_currency, "base_currency")
    quote_idx = _req_col(req.column_mapping.quote_currency, "quote_currency")
    rate_idx = _req_col(req.column_mapping.rate, "rate")
    ts_idx = _req_col(req.column_mapping.timestamp, "timestamp")
    inv_idx: int | None = None
    if req.column_mapping.is_inverted is not None:
        inv_idx = _req_col(req.column_mapping.is_inverted, "is_inverted")

    ds_id = dataset_id if dataset_id is not None else uuid4()
    vr_id = uuid4()
    collector = IssueCollector(
        validation_result_id=vr_id,
        max_issues_recorded=max_issues_recorded,
    )
    run_ts = datetime.now(UTC) if req.retrieved_at is None else req.retrieved_at.astimezone(UTC)

    expected_base = (
        req.expected_base_currency.strip().upper() if req.expected_base_currency else None
    )
    expected_quote = (
        req.expected_quote_currency.strip().upper() if req.expected_quote_currency else None
    )

    records: list[NormalizedFxRecord] = []
    seen_ts_by_pair: dict[tuple[str, str, datetime], Decimal] = {}
    seen_date_by_pair: dict[tuple[str, str, date], Decimal] = {}
    last_ts_by_pair: dict[tuple[str, str], datetime] = {}
    aware_flags: set[bool] = set()
    any_unconfirmed_bar = req.bar_convention_status == BarConventionStatus.UNCONFIRMED

    for row_num, row in enumerate(reader, start=1):
        if row_num > req.max_rows:
            raise MalformedResponseError(
                f"FX CSV exceeds max_rows ({req.max_rows}).", provider_code="user_csv"
            )
        if any(len(cell) > req.max_cell_length for cell in row):
            raise MalformedResponseError(
                f"Row {row_num} contains cell exceeding max_cell_length ({req.max_cell_length}).",
                provider_code="user_csv",
            )
        raw_row = {
            headers[i]: (row[i] if i < len(row) else "")
            for i in range(len(headers))
        }

        row_sevs: list[QualitySeverity] = []
        row_codes: list[str] = []

        def _flag(
            sev: QualitySeverity,
            code: str,
            msg: str,
            field_name: str,
            raw_val: object = None,
            *,
            _rn: int = row_num,
            _sevs: list[QualitySeverity] = row_sevs,
            _codes: list[str] = row_codes,
        ) -> None:
            collector.add(
                severity=sev,
                rule_code=code,
                message=msg,
                row_number=_rn,
                field_name=field_name,
                raw_value=raw_val,
            )
            _sevs.append(sev)
            _codes.append(code)

        if len(row) != len(headers):
            _flag(
                QualitySeverity.CRITICAL,
                "COLUMN_COUNT_MISMATCH",
                f"Expected {len(headers)} columns, got {len(row)}.",
                "row",
                str(len(row)),
            )

        base_ccy = (row[base_idx] if base_idx < len(row) else "").strip().upper()
        quote_ccy = (row[quote_idx] if quote_idx < len(row) else "").strip().upper()
        raw_rate = row[rate_idx] if rate_idx < len(row) else ""
        raw_ts = row[ts_idx] if ts_idx < len(row) else ""
        raw_inv = row[inv_idx] if (inv_idx is not None and inv_idx < len(row)) else None

        # Currency validation (never auto-correct or invent)
        if not _CURRENCY_RE.fullmatch(base_ccy):
            _flag(
                QualitySeverity.CRITICAL,
                "INVALID_BASE_CURRENCY",
                f"Invalid base_currency code: {base_ccy!r}.",
                "base_currency",
                base_ccy,
            )
        if not _CURRENCY_RE.fullmatch(quote_ccy):
            _flag(
                QualitySeverity.CRITICAL,
                "INVALID_QUOTE_CURRENCY",
                f"Invalid quote_currency code: {quote_ccy!r}.",
                "quote_currency",
                quote_ccy,
            )
        if base_ccy and quote_ccy and base_ccy == quote_ccy:
            _flag(
                QualitySeverity.CRITICAL,
                "IDENTICAL_CURRENCY_PAIR",
                f"base_currency and quote_currency must differ (got {base_ccy!r}).",
                "quote_currency",
                f"{base_ccy}/{quote_ccy}",
            )
        if expected_base and base_ccy != expected_base:
            _flag(
                QualitySeverity.CRITICAL,
                "CURRENCY_PAIR_MISMATCH",
                f"Expected base_currency {expected_base!r}, got {base_ccy!r}.",
                "base_currency",
                base_ccy,
            )
        if expected_quote and quote_ccy != expected_quote:
            _flag(
                QualitySeverity.CRITICAL,
                "CURRENCY_PAIR_MISMATCH",
                f"Expected quote_currency {expected_quote!r}, got {quote_ccy!r}.",
                "quote_currency",
                quote_ccy,
            )

        # is_inverted flag (never silently invert rate values!)
        is_inverted, inv_err = _parse_bool_flag(raw_inv)
        if inv_err is not None:
            _flag(QualitySeverity.CRITICAL, "INVALID_IS_INVERTED", inv_err, "is_inverted", raw_inv)

        # Exact Decimal rate validation (zero float intermediary)
        rate_dec: Decimal | None = None
        dec_res = parse_exact_decimal(raw_rate)
        if dec_res.error_code is not None or dec_res.value is None:
            _flag(
                QualitySeverity.CRITICAL,
                dec_res.error_code or "INVALID_RATE",
                dec_res.error_message or f"Invalid FX rate: {raw_rate!r}.",
                "rate",
                raw_rate,
            )
        elif dec_res.value <= Decimal(0):
            _flag(
                QualitySeverity.CRITICAL,
                "NON_POSITIVE_RATE",
                f"FX rate must be strictly positive (> 0), got {dec_res.value}.",
                "rate",
                raw_rate,
            )
        else:
            rate_dec = dec_res.value

        # Timestamp / daily-bar normalization (never invent midnight)
        ts_utc: datetime | None = None
        session_date: date | None = None
        ts_res = parse_full_timestamp(raw_ts, source_timezone=req.source_timezone)
        if ts_res.is_date_only and ts_res.error_code is None:
            daily_res = normalize_daily_date_only_bar(
                raw_ts,
                frequency=req.frequency,
                source_timezone=req.source_timezone,
                bar_label_convention=req.bar_label_convention,
                calendar_id=req.calendar_id,
            )
            session_date = daily_res.session_date
            ts_utc = daily_res.ts_utc
            if daily_res.bar_convention_status == BarConventionStatus.UNCONFIRMED:
                any_unconfirmed_bar = True
            if daily_res.error_code is not None:
                sev = (
                    QualitySeverity.CRITICAL
                    if daily_res.error_code == "INVALID_TIMESTAMP"
                    else QualitySeverity.HIGH
                )
                _flag(
                    sev,
                    daily_res.error_code,
                    daily_res.error_message or daily_res.error_code,
                    "timestamp",
                    raw_ts,
                )
        elif ts_res.error_code is not None:
            sev = (
                QualitySeverity.CRITICAL
                if ts_res.error_code == "INVALID_TIMESTAMP"
                else QualitySeverity.HIGH
            )
            _flag(
                sev,
                ts_res.error_code,
                ts_res.error_message or ts_res.error_code,
                "timestamp",
                raw_ts,
            )
        else:
            ts_utc = ts_res.ts_utc
            session_date = ts_res.session_date
            aware_flags.add(ts_res.is_aware)

        # Duplicates & ordering per pair
        pair_key = (base_ccy, quote_ccy)
        if rate_dec is not None and ts_utc is not None:
            prev_ts = last_ts_by_pair.get(pair_key)
            if prev_ts is not None and ts_utc < prev_ts:
                _flag(
                    QualitySeverity.HIGH,
                    "OUT_OF_ORDER_TIMESTAMP",
                    f"FX timestamp {ts_utc.isoformat()} precedes prior {prev_ts.isoformat()}.",
                    "timestamp",
                    raw_ts,
                )
            else:
                last_ts_by_pair[pair_key] = ts_utc

            ts_key = (base_ccy, quote_ccy, ts_utc)
            if ts_key in seen_ts_by_pair:
                if seen_ts_by_pair[ts_key] == rate_dec:
                    _flag(
                        QualitySeverity.HIGH,
                        "DUPLICATE_FX_TIMESTAMP",
                        f"Duplicate FX observation for {base_ccy}/{quote_ccy} at {ts_utc.isoformat()}.",
                        "timestamp",
                        raw_ts,
                    )
                else:
                    _flag(
                        QualitySeverity.CRITICAL,
                        "CONFLICTING_DUPLICATE_FX_RATE",
                        f"Conflicting FX rate for {base_ccy}/{quote_ccy} at {ts_utc.isoformat()}.",
                        "rate",
                        raw_rate,
                    )
            else:
                seen_ts_by_pair[ts_key] = rate_dec
        elif rate_dec is not None and session_date is not None:
            d_key = (base_ccy, quote_ccy, session_date)
            if d_key in seen_date_by_pair:
                if seen_date_by_pair[d_key] == rate_dec:
                    _flag(
                        QualitySeverity.HIGH,
                        "DUPLICATE_FX_SESSION_DATE",
                        f"Duplicate FX observation for {base_ccy}/{quote_ccy} on {session_date.isoformat()}.",
                        "timestamp",
                        raw_ts,
                    )
                else:
                    _flag(
                        QualitySeverity.CRITICAL,
                        "CONFLICTING_DUPLICATE_FX_RATE",
                        f"Conflicting FX rate for {base_ccy}/{quote_ccy} on {session_date.isoformat()}.",
                        "rate",
                        raw_rate,
                    )
            else:
                seen_date_by_pair[d_key] = rate_dec

        records.append(
            NormalizedFxRecord(
                id=uuid4(),
                source_row_number=row_num,
                base_currency=base_ccy,
                quote_currency=quote_ccy,
                ts_utc=ts_utc,
                session_date=session_date,
                source_timestamp=raw_ts,
                source_tz=req.source_timezone,
                rate=rate_dec,
                is_inverted=is_inverted,
                disposition=_disposition_from_severities(row_sevs),
                issue_codes=tuple(row_codes),
                raw_row=raw_row,
            )
        )

    if aware_flags == {True, False}:
        collector.add(
            severity=QualitySeverity.CRITICAL,
            rule_code="MIXED_TIMEZONE_AWARENESS",
            message="FX dataset mixes timezone-aware and naive timestamps.",
            field_name="timestamp",
        )

    outcome = collector.determine_outcome()
    vr = ValidationResult(
        id=vr_id,
        dataset_id=ds_id,
        validator_version=validator_version,
        outcome=outcome,
        critical_count=collector.critical_count,
        high_count=collector.high_count,
        medium_count=collector.medium_count,
        low_count=collector.low_count,
        checked_at=run_ts,
    )
    eff_conv = (
        BarConventionStatus.UNCONFIRMED
        if any_unconfirmed_bar
        else BarConventionStatus.CONFIRMED
    )
    return FxNormalizationReport(
        dataset_id=ds_id,
        file_name=safe_name,
        file_sha256=file_sha256,
        original_headers=tuple(headers),
        validation_result=vr,
        issues=collector.issues,
        issues_truncated=collector.issues_truncated,
        total_issue_count=collector.total_issue_count,
        records=tuple(records),
        accepted_count=sum(1 for r in records if r.disposition == "accepted"),
        warning_count=sum(1 for r in records if r.disposition == "warning"),
        quarantined_count=sum(1 for r in records if r.disposition == "quarantined"),
        rejected_count=sum(1 for r in records if r.disposition == "rejected"),
        effective_bar_convention_status=eff_conv,
    )
