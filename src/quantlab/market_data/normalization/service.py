"""Stage 3 & Stage 4 normalization and quality-validation service (Step 2.5.5).

Consumes provider-independent ``HistoricalOhlcvAcquisitionResult`` (Steps 2.2–2.4)
and emits immutable ``NormalizedObservationRecord`` entries, an append-only
``ValidationResult``, immutable ``DataQualityIssue[]``, and an explicit
5-gate ``EligibilityDecision``.

Zero database, API, or ``quantlab.engine`` dependencies.
"""

from collections.abc import Sequence
from datetime import datetime, time, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict

from quantlab.market_data.normalization.daily import normalize_daily_date_only_bar
from quantlab.market_data.normalization.decimal_parser import (
    check_precision_and_tick,
    parse_price_decimal,
    parse_volume_decimal,
)
from quantlab.market_data.normalization.quality_validator import (
    MAX_ISSUES_RECORDED,
    VALIDATOR_VERSION,
    IssueCollector,
    check_uniform_interval_gaps,
    validate_ohlcv_geometry,
)
from quantlab.market_data.normalization.timestamps import parse_full_timestamp
from quantlab.market_data.providers.base import (
    HistoricalOhlcvAcquisitionResult,
    check_production_entitlement,
)
from quantlab.market_data.providers.errors import (
    EntitlementRestrictedError,
    MalformedResponseError,
)
from quantlab.market_data.providers.synthetic_provider import (
    CALENDAR_POLICY as UNIFORM_UTC_CALENDAR_POLICY,
    FREQUENCY_TIMEDELTAS,
)
from quantlab.schemas import (
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    DataQualityIssue,
    Frequency,
    Instrument,
    LicenceStatus,
    OhlcvObservation,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    ValidationResult,
    VolumeStatus,
    validate_classification_invariants,
)

MAX_OBSERVATIONS = 100_000
HARD_MAX_OBSERVATIONS = 500_000

ObservationDisposition = Literal["accepted", "warning", "quarantined", "rejected"]


class NormalizedObservationRecord(BaseModel):
    """Per-row normalization & disposition record (keeps raw & canonical distinct)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_row_number: int
    source_timestamp: str
    disposition: ObservationDisposition
    observation: OhlcvObservation | None = None
    issue_codes: tuple[str, ...] = ()


class NormalizationAndValidationReport(BaseModel):
    """Immutable output of Stage 3 -> Stage 4 processing for one dataset."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    dataset_id: UUID
    validation_result: ValidationResult
    issues: tuple[DataQualityIssue, ...]
    issues_truncated: bool
    total_issue_count: int
    observations: tuple[NormalizedObservationRecord, ...]
    accepted_count: int
    warning_count: int
    quarantined_count: int
    rejected_count: int
    effective_bar_convention_status: BarConventionStatus
    normalization_version: str = VALIDATOR_VERSION


class EligibilityDecision(BaseModel):
    """Explicit 5-gate analytical-eligibility decision (never silently true)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    analytical_eligible: bool
    reasons: tuple[str, ...] = ()


def _is_verified_uniform_utc_synthetic(acquisition: HistoricalOhlcvAcquisitionResult) -> bool:
    """Return True iff explicit policy AND verified synthetic classification hold."""
    if acquisition.source_metadata.get("calendar_policy") != UNIFORM_UTC_CALENDAR_POLICY:
        return False
    if acquisition.is_synthetic is not True:
        return False
    if (
        acquisition.data_origin is not DataOrigin.SYNTHETIC
        or acquisition.temporal_class is not TemporalClass.NOT_APPLICABLE
    ):
        return False
    try:
        validate_classification_invariants(
            acquisition.data_origin,
            acquisition.temporal_class,
            acquisition.is_synthetic,
        )
    except ValueError:
        return False
    return True


def _disposition_from_severities(severities: Sequence[QualitySeverity]) -> ObservationDisposition:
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


def normalize_and_validate(
    acquisition: HistoricalOhlcvAcquisitionResult,
    *,
    dataset_id: UUID,
    instrument: Instrument | None = None,
    validator_version: str = VALIDATOR_VERSION,
    checked_at: datetime | None = None,
    max_issues_recorded: int = MAX_ISSUES_RECORDED,
    max_observations: int = MAX_OBSERVATIONS,
    session_open_time: time | None = None,
    session_close_time: time | None = None,
) -> NormalizationAndValidationReport:
    """Normalize and validate an acquisition result without mutating or repairing data."""
    if max_observations < 1 or max_observations > HARD_MAX_OBSERVATIONS:
        raise ValueError(f"max_observations must be within [1, {HARD_MAX_OBSERVATIONS}].")
    if len(acquisition.raw_bars) > max_observations:
        raise MalformedResponseError(
            f"Observation count ({len(acquisition.raw_bars)}) exceeds max_observations ({max_observations}).",
            provider_code=acquisition.provider_code,
        )

    vr_id = uuid4()
    collector = IssueCollector(
        validation_result_id=vr_id,
        max_issues_recorded=max_issues_recorded,
    )
    run_ts = datetime.now(timezone.utc) if checked_at is None else checked_at.astimezone(timezone.utc)

    seen_row_numbers: set[int] = set()
    seen_ts_values: dict[datetime, tuple[Decimal, Decimal, Decimal, Decimal, Decimal | None]] = {}
    aware_flags: set[bool] = set()
    last_ts_utc: datetime | None = None
    uniform_ts_sequence: list[tuple[int, datetime]] = []
    any_unconfirmed_bar = acquisition.bar_convention_status == BarConventionStatus.UNCONFIRMED

    records: list[NormalizedObservationRecord] = []
    price_precision = instrument.price_precision if instrument is not None else None
    tick_size = instrument.tick_size if instrument is not None else None

    for bar in acquisition.raw_bars:
        row_num = bar.source_row_number
        row_severities: list[QualitySeverity] = []
        row_codes: list[str] = []

        if row_num in seen_row_numbers:
            collector.add(
                severity=QualitySeverity.CRITICAL,
                rule_code="DUPLICATE_SOURCE_ROW_NUMBER",
                message=f"Duplicate source_row_number {row_num}.",
                row_number=row_num,
                field_name="source_row_number",
                raw_value=row_num,
            )
            row_severities.append(QualitySeverity.CRITICAL)
            row_codes.append("DUPLICATE_SOURCE_ROW_NUMBER")
        seen_row_numbers.add(row_num)

        # --- Timestamp / Daily-bar normalization ---
        ts_utc: datetime | None = None
        session_date = None
        ts_res = parse_full_timestamp(
            bar.source_timestamp, source_timezone=acquisition.source_timezone
        )
        if ts_res.is_date_only and ts_res.error_code is None:
            daily_res = normalize_daily_date_only_bar(
                bar.source_timestamp,
                frequency=acquisition.frequency,
                source_timezone=acquisition.source_timezone,
                bar_label_convention=acquisition.bar_label_convention,
                calendar_id=str(acquisition.source_metadata.get("calendar_id"))
                if acquisition.source_metadata.get("calendar_id") is not None
                else None,
                session_open_time=session_open_time,
                session_close_time=session_close_time,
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
                collector.add(
                    severity=sev,
                    rule_code=daily_res.error_code,
                    message=daily_res.error_message or daily_res.error_code,
                    row_number=row_num,
                    field_name="source_timestamp",
                    raw_value=bar.source_timestamp,
                )
                row_severities.append(sev)
                row_codes.append(daily_res.error_code)
        elif ts_res.error_code is not None:
            sev = (
                QualitySeverity.CRITICAL
                if ts_res.error_code == "INVALID_TIMESTAMP"
                else QualitySeverity.HIGH
            )
            collector.add(
                severity=sev,
                rule_code=ts_res.error_code,
                message=ts_res.error_message or ts_res.error_code,
                row_number=row_num,
                field_name="source_timestamp",
                raw_value=bar.source_timestamp,
            )
            row_severities.append(sev)
            row_codes.append(ts_res.error_code)
        else:
            ts_utc = ts_res.ts_utc
            session_date = ts_res.session_date
            aware_flags.add(ts_res.is_aware)

        # --- Exact Decimal price & volume normalization ---
        parsed_prices: dict[str, Decimal] = {}
        for field in ("open", "high", "low", "close"):
            raw_val = bar.payload.get(field)
            p_res = parse_price_decimal(raw_val)
            if p_res.value is None:
                code = p_res.error_code or "INVALID_NUMERIC"
                collector.add(
                    severity=QualitySeverity.CRITICAL,
                    rule_code=code,
                    message=p_res.error_message or code,
                    row_number=row_num,
                    field_name=field,
                    raw_value=raw_val,
                )
                row_severities.append(QualitySeverity.CRITICAL)
                row_codes.append(code)
            else:
                parsed_prices[field] = p_res.value

        raw_vol = bar.payload.get("volume")
        v_res = parse_volume_decimal(raw_vol, declares_no_volume=acquisition.declares_no_volume)
        if v_res.error_code is not None:
            collector.add(
                severity=QualitySeverity.CRITICAL,
                rule_code=v_res.error_code,
                message=v_res.error_message or v_res.error_code,
                row_number=row_num,
                field_name="volume",
                raw_value=raw_vol,
            )
            row_severities.append(QualitySeverity.CRITICAL)
            row_codes.append(v_res.error_code)
        elif v_res.volume_status == VolumeStatus.MISSING_UPSTREAM:
            collector.add(
                severity=QualitySeverity.MEDIUM,
                rule_code="MISSING_VOLUME_UPSTREAM",
                message="Volume cell is missing and provider did not declare no-volume.",
                row_number=row_num,
                field_name="volume",
                raw_value=raw_vol,
            )
            row_severities.append(QualitySeverity.MEDIUM)
            row_codes.append("MISSING_VOLUME_UPSTREAM")
        elif v_res.volume_status == VolumeStatus.ZERO:
            collector.add(
                severity=QualitySeverity.LOW,
                rule_code="ZERO_VOLUME_BAR",
                message="Explicit zero volume observation.",
                row_number=row_num,
                field_name="volume",
                raw_value=raw_vol,
            )
            row_severities.append(QualitySeverity.LOW)
            row_codes.append("ZERO_VOLUME_BAR")

        # --- Precision / tick-size checks (LOW, non-mutating) ---
        if price_precision is not None or tick_size is not None:
            for field, price_val in parsed_prices.items():
                for code, msg in check_precision_and_tick(
                    price_val, price_precision=price_precision, tick_size=tick_size
                ):
                    collector.add(
                        severity=QualitySeverity.LOW,
                        rule_code=code,
                        message=msg,
                        row_number=row_num,
                        field_name=field,
                        raw_value=price_val,
                    )
                    row_severities.append(QualitySeverity.LOW)
                    row_codes.append(code)

        # --- Geometry checks (never swaps or repairs) ---
        obs: OhlcvObservation | None = None
        if len(parsed_prices) == 4 and v_res.volume_status is not None:
            geom_sevs = validate_ohlcv_geometry(
                open_price=parsed_prices["open"],
                high_price=parsed_prices["high"],
                low_price=parsed_prices["low"],
                close_price=parsed_prices["close"],
                row_number=row_num,
                collector=collector,
            )
            row_severities.extend(geom_sevs)
            if QualitySeverity.CRITICAL in geom_sevs:
                row_codes.append("OHLC_LOW_ABOVE_HIGH")
            if QualitySeverity.HIGH in geom_sevs:
                row_codes.append("OHLC_GEOMETRY_VIOLATION")

            obs = OhlcvObservation(
                id=uuid4(),
                dataset_id=dataset_id,
                source_row_number=row_num,
                ts_utc=ts_utc,
                session_date=session_date,
                source_timestamp=bar.source_timestamp,
                source_tz=acquisition.source_timezone,
                open=parsed_prices["open"],
                high=parsed_prices["high"],
                low=parsed_prices["low"],
                close=parsed_prices["close"],
                volume=v_res.value,
                volume_status=v_res.volume_status,
            )

        # --- Duplicate & ordering checks (never sorts or drops) ---
        if ts_utc is not None:
            if last_ts_utc is not None and ts_utc < last_ts_utc:
                collector.add(
                    severity=QualitySeverity.HIGH,
                    rule_code="OUT_OF_ORDER_TIMESTAMP",
                    message=f"Timestamp {ts_utc.isoformat()} precedes prior row timestamp {last_ts_utc.isoformat()}.",
                    row_number=row_num,
                    field_name="ts_utc",
                    raw_value=bar.source_timestamp,
                )
                row_severities.append(QualitySeverity.HIGH)
                row_codes.append("OUT_OF_ORDER_TIMESTAMP")
            last_ts_utc = ts_utc
            uniform_ts_sequence.append((row_num, ts_utc))

            if len(parsed_prices) == 4:
                sig = (
                    parsed_prices["open"],
                    parsed_prices["high"],
                    parsed_prices["low"],
                    parsed_prices["close"],
                    v_res.value,
                )
                if ts_utc in seen_ts_values:
                    if seen_ts_values[ts_utc] == sig:
                        collector.add(
                            severity=QualitySeverity.HIGH,
                            rule_code="DUPLICATE_TIMESTAMP",
                            message=f"Exact duplicate observation at {ts_utc.isoformat()}.",
                            row_number=row_num,
                            field_name="ts_utc",
                            raw_value=bar.source_timestamp,
                        )
                        row_severities.append(QualitySeverity.HIGH)
                        row_codes.append("DUPLICATE_TIMESTAMP")
                    else:
                        collector.add(
                            severity=QualitySeverity.CRITICAL,
                            rule_code="CONFLICTING_DUPLICATE_TIMESTAMP",
                            message=f"Conflicting OHLCV values at timestamp {ts_utc.isoformat()}.",
                            row_number=row_num,
                            field_name="ts_utc",
                            raw_value=bar.source_timestamp,
                        )
                        row_severities.append(QualitySeverity.CRITICAL)
                        row_codes.append("CONFLICTING_DUPLICATE_TIMESTAMP")
                else:
                    seen_ts_values[ts_utc] = sig

        disposition = _disposition_from_severities(row_severities)
        records.append(
            NormalizedObservationRecord(
                source_row_number=row_num,
                source_timestamp=bar.source_timestamp,
                disposition=disposition,
                observation=obs,
                issue_codes=tuple(row_codes),
            )
        )

    # Mixed aware & naive full timestamps across dataset
    if aware_flags == {True, False}:
        collector.add(
            severity=QualitySeverity.CRITICAL,
            rule_code="MIXED_TIMEZONE_AWARENESS",
            message="Dataset mixes timezone-aware and naive full timestamps.",
            field_name="source_timestamp",
        )

    # Deterministic gap detection ONLY on verified synthetic uniform-UTC series
    if (
        _is_verified_uniform_utc_synthetic(acquisition)
        and acquisition.frequency in FREQUENCY_TIMEDELTAS
        and len(uniform_ts_sequence) > 1
    ):
        check_uniform_interval_gaps(
            ordered_timestamps=uniform_ts_sequence,
            expected_step=FREQUENCY_TIMEDELTAS[acquisition.frequency],
            collector=collector,
        )

    outcome = collector.determine_outcome()
    vr = ValidationResult(
        id=vr_id,
        dataset_id=dataset_id,
        validator_version=validator_version,
        outcome=outcome,
        critical_count=collector.critical_count,
        high_count=collector.high_count,
        medium_count=collector.medium_count,
        low_count=collector.low_count,
        checked_at=run_ts,
    )

    accepted = sum(1 for r in records if r.disposition == "accepted")
    warning = sum(1 for r in records if r.disposition == "warning")
    quarantined = sum(1 for r in records if r.disposition == "quarantined")
    rejected = sum(1 for r in records if r.disposition == "rejected")
    effective_conv = (
        BarConventionStatus.UNCONFIRMED
        if any_unconfirmed_bar
        else BarConventionStatus.CONFIRMED
    )

    return NormalizationAndValidationReport(
        dataset_id=dataset_id,
        validation_result=vr,
        issues=collector.issues,
        issues_truncated=collector.issues_truncated,
        total_issue_count=collector.total_issue_count,
        observations=tuple(records),
        accepted_count=accepted,
        warning_count=warning,
        quarantined_count=quarantined,
        rejected_count=rejected,
        effective_bar_convention_status=effective_conv,
    )


def select_latest_validation_result(
    results: Sequence[ValidationResult],
    *,
    dataset_id: UUID,
) -> ValidationResult | None:
    """Deterministically pick the latest append-only ``ValidationResult``."""
    matching = [r for r in results if r.dataset_id == dataset_id]
    if not matching:
        return None
    return max(matching, key=lambda r: (r.checked_at, str(r.id)))


def evaluate_analytical_eligibility(
    *,
    latest_validation: ValidationResult | None,
    bar_convention_status: BarConventionStatus,
    provider_code: str,
    licence_status: LicenceStatus,
    availability: AvailabilityStatus,
    data_origin: DataOrigin,
    temporal_class: TemporalClass,
    is_synthetic: bool,
    source_enabled: bool = True,
    issues_truncated: bool = False,
) -> EligibilityDecision:
    """Evaluate all 5 mandatory analytical-eligibility gates (never silent)."""
    reasons: list[str] = []

    if latest_validation is None:
        reasons.append("No ValidationResult available.")
    elif latest_validation.outcome != ValidationOutcome.VALID:
        reasons.append(f"Latest ValidationResult outcome is {latest_validation.outcome.value!r}, not 'valid'.")

    if issues_truncated:
        reasons.append("Validation issue list was truncated; dataset cannot be certified eligible.")

    if bar_convention_status != BarConventionStatus.CONFIRMED:
        reasons.append(f"bar_convention_status is {bar_convention_status.value!r}, not 'confirmed'.")

    try:
        check_production_entitlement(
            provider_code=provider_code,
            licence_status=licence_status,
            availability=availability,
            data_origin=data_origin,
            temporal_class=temporal_class,
            is_synthetic=is_synthetic,
        )
    except EntitlementRestrictedError as exc:
        reasons.append(f"Entitlement restricted: {exc.message}")

    if not source_enabled:
        reasons.append("Dataset/source status is disabled or revoked.")

    return EligibilityDecision(analytical_eligible=len(reasons) == 0, reasons=tuple(reasons))
