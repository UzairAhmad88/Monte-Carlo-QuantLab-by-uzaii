"""User-uploaded CSV market-data provider (Step 2.3 — ADR-016 Stages 1 & 2).

Pure Python standard-library implementation built strictly on the accepted
Step 2.1 canonical schemas and Step 2.2 provider contracts:
- Implements ``BaseDataProvider`` only (NOT ``HistoricalBarFetcher``).
- Operates strictly at **Stage 1 (Source Acquisition) -> Stage 2 (Raw Ingestion)**.
  Does NOT compute ``ts_utc``, parse prices with ``float()``, sort rows,
  deduplicate rows, check OHLC geometry, execute formulas, or access the
  filesystem, network, or database.
- **Licensing (ADR-008, Decision A):** ``LicenceStatus.CLEARED`` applies ONLY
  when the uploader supplies an explicit ``CsvRightsAttestation`` asserting
  rights for their own permitted internal analytical use. This is a user
  assertion — NOT independent legal verification or a commercial redistribution,
  public display, sublicensing, or resale licence.
- **Source preservation (Decision B):** Complete original header and every
  row value (including unmapped columns) are preserved verbatim inside deeply
  immutable ``RawBarRecord.payload`` (``columns`` + canonical raw keys).
- **Formula-like content (Decision C):** Cells beginning with ``=``, ``+``,
  ``-``, ``@``, ``\\t``, or ``\\r`` are preserved unchanged and never executed.
  Formula neutralization belongs at the future CSV export boundary.
- **Resource limits (Decision D):** Configurable defaults with hard upper caps;
  file size checked in bytes before decoding; row limit counts data rows only.
"""

import csv
from datetime import datetime, timezone
import hashlib
import io
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from quantlab.market_data.providers.base import (
    BaseDataProvider,
    HistoricalOhlcvAcquisitionResult,
    ProviderCapabilities,
    RawBarRecord,
    SymbolMapping,
    check_production_entitlement,
    resolve_explicit_metadata,
)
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
)

DEFAULT_MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB
HARD_MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB

DEFAULT_MAX_ROWS = 100_000
HARD_MAX_ROWS = 500_000

DEFAULT_MAX_COLUMNS = 64
HARD_MAX_COLUMNS = 256

DEFAULT_MAX_CELL_LENGTH = 1_024
HARD_MAX_CELL_LENGTH = 4_096

ALLOWED_DELIMITERS: frozenset[str] = frozenset({",", ";", "\t"})
PERMITTED_ATTESTATION_SCOPES: frozenset[str] = frozenset(
    {"internal_research_only", "internal_analytical_use"}
)
_UTF8_BOM = b"\xef\xbb\xbf"
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_MAX_FILENAME_LENGTH = 128


def _validate_iana_tz_optional(value: str | None) -> str | None:
    if value is None:
        return None
    if not value.strip():
        raise ValueError("Timezone must be a non-empty IANA identifier or None.")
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


def normalize_header_name(name: str) -> str:
    """Normalize a header cell strictly for matching (strip + lowercase)."""
    return name.strip().lower()


def compute_raw_sha256(raw_bytes: bytes) -> str:
    """Compute SHA-256 hex digest over exact unmodified input bytes (pre-BOM)."""
    return hashlib.sha256(raw_bytes).hexdigest()


def sanitize_filename(file_name: str) -> str:
    """Sanitize uploaded filename metadata against traversal and control chars.

    Never used to open any file on disk; pure metadata hygiene only.
    """
    cleaned = _CONTROL_CHARS_RE.sub("", file_name).replace("\\", "/")
    base = cleaned.rsplit("/", 1)[-1].strip()
    if not base or base in (".", ".."):
        return "upload.csv"
    return base[:_MAX_FILENAME_LENGTH]


def decode_csv_bytes(raw_bytes: bytes) -> tuple[str, bool]:
    """Reject null bytes and decode raw bytes strictly as UTF-8 (optional BOM).

    Returns ``(decoded_text, had_utf8_bom)``.
    """
    if b"\x00" in raw_bytes:
        raise MalformedResponseError(
            "CSV payload contains null bytes (binary input rejected).",
            provider_code="user_csv",
        )
    had_bom = raw_bytes.startswith(_UTF8_BOM)
    payload = raw_bytes[len(_UTF8_BOM) :] if had_bom else raw_bytes
    try:
        text = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise MalformedResponseError(
            f"CSV payload is not valid UTF-8 (byte offset {exc.start}).",
            provider_code="user_csv",
        ) from exc
    return text, had_bom


class CsvColumnMapping(BaseModel):
    """Explicit column-name mapping from CSV headers to canonical raw fields."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    timestamp: str = Field(min_length=1)
    open: str = Field(min_length=1)
    high: str = Field(min_length=1)
    low: str = Field(min_length=1)
    close: str = Field(min_length=1)
    volume: str | None = None

    @field_validator("timestamp", "open", "high", "low", "close")
    @classmethod
    def check_required_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Column mapping name must not be blank.")
        return value

    @field_validator("volume")
    @classmethod
    def check_optional_volume_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value.strip():
            raise ValueError("volume column mapping name must not be blank when provided.")
        return value

    @model_validator(mode="after")
    def check_unique_targets(self) -> "CsvColumnMapping":
        seen: dict[str, str] = {}
        pairs: list[tuple[str, str]] = [
            ("timestamp", self.timestamp),
            ("open", self.open),
            ("high", self.high),
            ("low", self.low),
            ("close", self.close),
        ]
        if self.volume is not None:
            pairs.append(("volume", self.volume))
        for logical, col_name in pairs:
            norm = normalize_header_name(col_name)
            if norm in seen:
                raise ValueError(
                    f"Duplicate/ambiguous column mapping: {logical!r} and {seen[norm]!r} "
                    f"both map to {norm!r}."
                )
            seen[norm] = logical
        return self


class CsvParseOptions(BaseModel):
    """Configurable CSV parsing options bounded by hard upper caps (Decision D)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    delimiter: str = ","
    max_file_bytes: int = Field(default=DEFAULT_MAX_FILE_BYTES, ge=1, le=HARD_MAX_FILE_BYTES)
    max_rows: int = Field(default=DEFAULT_MAX_ROWS, ge=1, le=HARD_MAX_ROWS)
    max_columns: int = Field(default=DEFAULT_MAX_COLUMNS, ge=1, le=HARD_MAX_COLUMNS)
    max_cell_length: int = Field(default=DEFAULT_MAX_CELL_LENGTH, ge=1, le=HARD_MAX_CELL_LENGTH)

    @field_validator("delimiter")
    @classmethod
    def check_delimiter(cls, value: str) -> str:
        if value not in ALLOWED_DELIMITERS:
            raise ValueError(
                f"Unsupported delimiter {value!r}; allowed values are ',', ';', and '\\t'."
            )
        return value


class CsvRightsAttestation(BaseModel):
    """Explicit uploader assertion of rights for internal analytical use (ADR-008).

    **Important:** This is a user assertion, NOT independent legal verification
    and NOT a commercial redistribution, public display, sublicensing, or resale
    licence. Commercial use requires a separate rights review.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    scope: str = Field(min_length=1)
    actor: str = Field(min_length=1)
    attested_at: datetime
    note: str | None = None

    @field_validator("scope")
    @classmethod
    def check_permitted_scope(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Rights attestation scope must not be blank.")
        if cleaned not in PERMITTED_ATTESTATION_SCOPES:
            allowed = ", ".join(sorted(PERMITTED_ATTESTATION_SCOPES))
            raise ValueError(
                f"Unsupported rights attestation scope {value!r}; "
                f"only permitted internal-use scopes are allowed ({allowed})."
            )
        return cleaned

    @field_validator("actor")
    @classmethod
    def check_non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Rights attestation actor must not be blank.")
        return cleaned

    @field_validator("attested_at")
    @classmethod
    def check_attested_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)


class CsvAcquisitionRequest(BaseModel):
    """Validated request for in-memory uploaded CSV ingestion (Step 2.3)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    raw_bytes: bytes
    file_name: str = Field(min_length=1)
    mapping: SymbolMapping
    temporal_class: TemporalClass
    frequency: Frequency
    source_timezone: str | None = None
    bar_label_convention: BarLabelConvention = BarLabelConvention.UNCONFIRMED
    bar_convention_status: BarConventionStatus = BarConventionStatus.UNCONFIRMED
    calendar_id: str | None = None
    column_mapping: CsvColumnMapping
    parse_options: CsvParseOptions = Field(default_factory=CsvParseOptions)
    rights_attestation: CsvRightsAttestation
    declares_no_volume: bool = False
    retrieved_at: datetime

    @field_validator("temporal_class")
    @classmethod
    def check_temporal_class(cls, value: TemporalClass) -> TemporalClass:
        if value == TemporalClass.NOT_APPLICABLE:
            raise ValueError(
                "User CSV requires an explicit applicable temporal_class "
                "('historical', 'delayed', or 'live')."
            )
        return value

    @field_validator("source_timezone")
    @classmethod
    def check_source_timezone(cls, value: str | None) -> str | None:
        return _validate_iana_tz_optional(value)

    @field_validator("retrieved_at")
    @classmethod
    def check_retrieved_at(cls, value: datetime) -> datetime:
        return _validate_utc_aware(value)

    @model_validator(mode="after")
    def check_convention_and_volume_flags(self) -> "CsvAcquisitionRequest":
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
        if self.declares_no_volume and self.column_mapping.volume is not None:
            raise ValueError(
                "declares_no_volume=True conflicts with an explicit volume column mapping."
            )
        return self


def _parse_bounded_csv_rows(
    text: str,
    *,
    column_mapping: CsvColumnMapping,
    parse_options: CsvParseOptions,
    declares_no_volume: bool,
) -> tuple[list[str], tuple[RawBarRecord, ...]]:
    """Parse CSV text with strict bounds, preserving all headers, rows, and values."""
    stream = io.StringIO(text, newline="")
    reader = csv.reader(stream, delimiter=parse_options.delimiter, strict=True)

    try:
        header = next(reader, None)
    except csv.Error as exc:
        raise MalformedResponseError(
            f"Malformed CSV header syntax: {exc}",
            provider_code="user_csv",
        ) from exc

    if header is None or len(header) == 0:
        raise MalformedResponseError(
            "CSV payload is empty (missing header row).",
            provider_code="user_csv",
        )
    if len(header) > parse_options.max_columns:
        raise MalformedResponseError(
            f"CSV header exceeds max_columns limit ({len(header)} > {parse_options.max_columns}).",
            provider_code="user_csv",
        )

    norm_to_index: dict[str, int] = {}
    for col_idx, raw_col in enumerate(header):
        if len(raw_col) > parse_options.max_cell_length:
            raise MalformedResponseError(
                f"CSV header cell at column {col_idx + 1} exceeds max_cell_length "
                f"({len(raw_col)} > {parse_options.max_cell_length}).",
                provider_code="user_csv",
            )
        norm = normalize_header_name(raw_col)
        if not norm:
            raise MalformedResponseError(
                f"CSV header column {col_idx + 1} is empty.",
                provider_code="user_csv",
            )
        if norm in norm_to_index:
            raise MalformedResponseError(
                f"Duplicate CSV header after normalization: {raw_col!r}.",
                provider_code="user_csv",
            )
        norm_to_index[norm] = col_idx

    required_fields = {
        "timestamp": column_mapping.timestamp,
        "open": column_mapping.open,
        "high": column_mapping.high,
        "low": column_mapping.low,
        "close": column_mapping.close,
    }
    resolved_indices: dict[str, int] = {}
    for logical, mapped_name in required_fields.items():
        norm = normalize_header_name(mapped_name)
        if norm not in norm_to_index:
            raise MalformedResponseError(
                f"Required mapped column {mapped_name!r} (for {logical!r}) not found in CSV header.",
                provider_code="user_csv",
            )
        resolved_indices[logical] = norm_to_index[norm]

    volume_idx: int | None = None
    if column_mapping.volume is not None:
        vol_norm = normalize_header_name(column_mapping.volume)
        if vol_norm not in norm_to_index:
            raise MalformedResponseError(
                f"Mapped volume column {column_mapping.volume!r} not found in CSV header.",
                provider_code="user_csv",
            )
        volume_idx = norm_to_index[vol_norm]
    elif not declares_no_volume:
        raise InvalidSourceMetadataError(
            "No volume column mapped and declares_no_volume=False. "
            "Either map a volume column or explicitly set declares_no_volume=True.",
            provider_code="user_csv",
        )

    raw_bars: list[RawBarRecord] = []
    header_len = len(header)
    data_row_num = 0

    try:
        for row in reader:
            data_row_num += 1
            if data_row_num > parse_options.max_rows:
                raise MalformedResponseError(
                    f"CSV exceeds max_rows limit of {parse_options.max_rows} data rows.",
                    provider_code="user_csv",
                )
            if len(row) != header_len:
                raise MalformedResponseError(
                    f"CSV row {data_row_num} has {len(row)} columns, expected {header_len}.",
                    provider_code="user_csv",
                )
            for col_idx, cell in enumerate(row):
                if len(cell) > parse_options.max_cell_length:
                    raise MalformedResponseError(
                        f"CSV row {data_row_num}, column {col_idx + 1} exceeds max_cell_length "
                        f"({len(cell)} > {parse_options.max_cell_length}).",
                        provider_code="user_csv",
                    )

            source_ts = row[resolved_indices["timestamp"]]
            if not source_ts:
                raise MalformedResponseError(
                    f"CSV row {data_row_num} has an empty required timestamp cell.",
                    provider_code="user_csv",
                )

            # Decision B: preserve ALL original headers/values (incl. unmapped columns)
            # verbatim under "columns", alongside canonical raw keys.
            original_columns: dict[str, str] = {
                header[i]: row[i] for i in range(header_len)
            }
            vol_value: str | None = None if volume_idx is None else row[volume_idx]
            payload: dict[str, Any] = {
                "open": row[resolved_indices["open"]],
                "high": row[resolved_indices["high"]],
                "low": row[resolved_indices["low"]],
                "close": row[resolved_indices["close"]],
                "volume": vol_value,
                "columns": original_columns,
            }
            raw_bars.append(
                RawBarRecord(
                    source_row_number=data_row_num,
                    source_timestamp=source_ts,
                    payload=payload,  # type: ignore[arg-type]
                )
            )
    except csv.Error as exc:
        raise MalformedResponseError(
            f"Malformed CSV syntax near data row {data_row_num}: {exc}",
            provider_code="user_csv",
        ) from exc

    if not raw_bars:
        raise MalformedResponseError(
            "CSV contains a header row but zero data rows.",
            provider_code="user_csv",
        )

    return header, tuple(raw_bars)


class CsvMarketDataProvider(BaseDataProvider):
    """First-class provider for user-uploaded CSV files (ADR-016 Stages 1 & 2).

    Does NOT implement ``HistoricalBarFetcher`` because uploaded file ingestion
    is fundamentally different from pull-based remote time-window fetches.
    """

    @property
    def provider_code(self) -> str:
        return "user_csv"

    @property
    def default_origin(self) -> DataOrigin:
        return DataOrigin.USER_CSV

    @property
    def licence_status(self) -> LicenceStatus:
        """``CLEARED`` solely for uploader-attested internal analytical use (ADR-008)."""
        return LicenceStatus.CLEARED

    def describe_capabilities(self) -> ProviderCapabilities:
        """Return technical capabilities for CSV upload.

        Note: ``licence_status=CLEARED`` is strictly **conditional** on a valid
        per-request ``CsvRightsAttestation`` with a permitted internal-use scope
        (``acquire_from_bytes`` enforces this on every call). It does NOT imply
        unconditional pre-clearance or commercial redistribution rights.
        """
        return ProviderCapabilities(
            provider_code=self.provider_code,
            default_origin=self.default_origin,
            licence_status=self.licence_status,
            supported_frequencies=frozenset(Frequency),
            supported_markets=frozenset(),
            supports_historical_fetch=False,
            supports_file_upload=True,
            supports_volume=True,
            declares_no_volume=False,
            requires_auth=False,
            max_rows_per_request=DEFAULT_MAX_ROWS,
            requires_request_attestation=True,
            commercial_redistribution_permitted=False,
        )

    def acquire_from_bytes(
        self, request: CsvAcquisitionRequest
    ) -> HistoricalOhlcvAcquisitionResult:
        """Acquire raw CSV bytes into a deeply immutable acquisition result."""
        if not isinstance(request, CsvAcquisitionRequest):
            raise MalformedResponseError(
                "request must be a valid CsvAcquisitionRequest instance.",
                provider_code=self.provider_code,
            )

        # Decision A: fail closed if attestation missing, wrong type, or unsupported scope.
        if not isinstance(request.rights_attestation, CsvRightsAttestation):
            raise EntitlementRestrictedError(
                "Explicit user rights attestation is required for CSV acquisition (ADR-008).",
                provider_code=self.provider_code,
            )
        if request.rights_attestation.scope not in PERMITTED_ATTESTATION_SCOPES:
            raise EntitlementRestrictedError(
                f"Unsupported rights attestation scope {request.rights_attestation.scope!r} "
                "is not permitted for CSV acquisition (ADR-008).",
                provider_code=self.provider_code,
            )

        check_production_entitlement(
            provider_code=self.provider_code,
            licence_status=self.licence_status,
            availability=AvailabilityStatus.ENABLED,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=request.temporal_class,
            is_synthetic=False,
        )

        # Resolve metadata across request vs. SymbolMapping (no override bypass).
        effective_tz = resolve_explicit_metadata(
            field_name="source_timezone",
            declared_values=[
                ("request", request.source_timezone),
                ("provider_mapping", request.mapping.declared_source_timezone),
            ],
        )

        req_conv = (
            None
            if request.bar_label_convention == BarLabelConvention.UNCONFIRMED
            else request.bar_label_convention.value
        )
        map_conv = (
            None
            if request.mapping.bar_label_convention == BarLabelConvention.UNCONFIRMED
            else request.mapping.bar_label_convention.value
        )
        resolved_conv_str = resolve_explicit_metadata(
            field_name="bar_label_convention",
            declared_values=[
                ("request", req_conv),
                ("provider_mapping", map_conv),
            ],
        )
        effective_conv = (
            BarLabelConvention.UNCONFIRMED
            if resolved_conv_str is None
            else BarLabelConvention(resolved_conv_str)
        )
        effective_conv_status = (
            BarConventionStatus.UNCONFIRMED
            if effective_conv == BarLabelConvention.UNCONFIRMED
            else BarConventionStatus.CONFIRMED
        )

        # Decision D: measure byte size BEFORE decoding or hashing work beyond bounds.
        if len(request.raw_bytes) > request.parse_options.max_file_bytes:
            raise MalformedResponseError(
                f"CSV file size ({len(request.raw_bytes)} bytes) exceeds max_file_bytes "
                f"({request.parse_options.max_file_bytes} bytes).",
                provider_code=self.provider_code,
            )

        content_sha256 = compute_raw_sha256(request.raw_bytes)
        text, had_bom = decode_csv_bytes(request.raw_bytes)
        header, raw_bars = _parse_bounded_csv_rows(
            text,
            column_mapping=request.column_mapping,
            parse_options=request.parse_options,
            declares_no_volume=request.declares_no_volume,
        )

        safe_name = sanitize_filename(request.file_name)
        source_metadata: dict[str, Any] = {
            "file_name": safe_name,
            "content_sha256": content_sha256,
            "byte_length": len(request.raw_bytes),
            "encoding": "utf-8",
            "had_utf8_bom": had_bom,
            "delimiter": request.parse_options.delimiter,
            "header_row_original": header,
            "row_count": len(raw_bars),
            "calendar_id": request.calendar_id,
            "declares_no_volume": request.declares_no_volume,
            "column_mapping": {
                "timestamp": request.column_mapping.timestamp,
                "open": request.column_mapping.open,
                "high": request.column_mapping.high,
                "low": request.column_mapping.low,
                "close": request.column_mapping.close,
                "volume": request.column_mapping.volume,
            },
            "rights_attestation": {
                "kind": "user_assertion_internal_use_only",
                "is_commercial_licence": False,
                "scope": request.rights_attestation.scope,
                "actor": request.rights_attestation.actor,
                "attested_at": request.rights_attestation.attested_at.isoformat(),
                "note": request.rights_attestation.note,
            },
        }

        return HistoricalOhlcvAcquisitionResult(
            provider_code=self.provider_code,
            mapping=request.mapping,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=request.temporal_class,
            is_synthetic=False,
            frequency=request.frequency,
            retrieved_at=request.retrieved_at,
            source_timezone=effective_tz,
            bar_label_convention=effective_conv,
            bar_convention_status=effective_conv_status,
            declares_no_volume=request.declares_no_volume,
            raw_bars=raw_bars,
            source_metadata=source_metadata,  # type: ignore[arg-type]
            capability_notes=(
                "User-uploaded CSV; raw strings preserved verbatim without normalization.",
                "Rights attestation is a user assertion for internal analytical use only (ADR-008).",
            ),
        )
