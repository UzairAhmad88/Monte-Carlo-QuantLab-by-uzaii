"""Comprehensive offline tests for Step 2.5 normalization & quality engine."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import uuid

import pytest

from quantlab.market_data.normalization import (
    HARD_MAX_OBSERVATIONS,
    IssueCollector,
    MAX_EXPONENT,
    MAX_NUMERIC_STRING_LENGTH,
    MAX_SCALE,
    MAX_SIGNIFICANT_DIGITS,
    MAX_TIMESTAMP_STRING_LENGTH,
    MIN_EXPONENT,
    VALIDATOR_VERSION,
    check_precision_and_tick,
    evaluate_analytical_eligibility,
    format_canonical_decimal,
    normalize_and_validate,
    normalize_daily_date_only_bar,
    parse_exact_decimal,
    parse_full_timestamp,
    parse_price_decimal,
    parse_volume_decimal,
    select_latest_validation_result,
)
from quantlab.market_data.providers import (
    CsvAcquisitionRequest,
    CsvColumnMapping,
    CsvMarketDataProvider,
    CsvRightsAttestation,
    HistoricalOhlcvAcquisitionResult,
    MalformedResponseError,
    RawBarRecord,
    SymbolMapping,
    SyntheticGenerationRequest,
    SyntheticMarketDataProvider,
    UnsupportedFrequencyError,
)
from quantlab.schemas import (
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    Instrument,
    LicenceStatus,
    QualitySeverity,
    TemporalClass,
    ValidationOutcome,
    VolumeStatus,
)

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)


def _make_mapping(**overrides: object) -> SymbolMapping:
    data: dict[str, object] = {
        "instrument_id": uuid.uuid4(),
        "canonical_symbol": "PSO",
        "provider_code": "user_csv",
        "provider_symbol": "PSO",
        "declared_source_timezone": "UTC",
        "bar_label_convention": BarLabelConvention.OPEN,
        "bar_convention_status": BarConventionStatus.CONFIRMED,
    }
    data.update(overrides)
    return SymbolMapping(**data)


def _make_acq(
    bars: list[RawBarRecord],
    *,
    source_timezone: str | None = "UTC",
    bar_label_convention: BarLabelConvention = BarLabelConvention.OPEN,
    bar_convention_status: BarConventionStatus = BarConventionStatus.CONFIRMED,
    frequency: Frequency = Frequency.D1,
    declares_no_volume: bool = False,
    data_origin: DataOrigin = DataOrigin.USER_CSV,
    temporal_class: TemporalClass = TemporalClass.HISTORICAL,
    is_synthetic: bool = False,
    source_metadata: dict[str, object] | None = None,
) -> HistoricalOhlcvAcquisitionResult:
    return HistoricalOhlcvAcquisitionResult(
        provider_code="user_csv" if not is_synthetic else "synthetic_gbm",
        mapping=_make_mapping(
            declared_source_timezone=source_timezone,
            bar_label_convention=bar_label_convention,
            bar_convention_status=bar_convention_status,
        ),
        data_origin=data_origin,
        temporal_class=temporal_class,
        is_synthetic=is_synthetic,
        frequency=frequency,
        retrieved_at=UTC_NOW,
        source_timezone=source_timezone,
        bar_label_convention=bar_label_convention,
        bar_convention_status=bar_convention_status,
        declares_no_volume=declares_no_volume,
        raw_bars=tuple(bars),
        source_metadata=source_metadata or {},  # type: ignore[arg-type]
    )


def _bar(
    row: int,
    ts: str,
    o: object = "100.00",
    h: object = "105.00",
    l: object = "99.00",
    c: object = "102.00",
    v: object = "1000",
) -> RawBarRecord:
    return RawBarRecord(
        source_row_number=row,
        source_timestamp=ts,
        payload={"open": o, "high": h, "low": l, "close": c, "volume": v},  # type: ignore[arg-type]
    )


# ---------------------------------------------------------------------------
# 1. Exact Decimal parsing & instrument precision/tick checks
# ---------------------------------------------------------------------------


def test_exact_decimal_parsing_and_bounds() -> None:
    assert parse_exact_decimal("123.4567890123456789").value == Decimal("123.4567890123456789")
    assert parse_exact_decimal("1.25e2").value == Decimal("1.25E+2")
    assert parse_exact_decimal(42).value == Decimal("42")
    assert format_canonical_decimal(Decimal("-0.00")) == "0"
    assert format_canonical_decimal(Decimal("1.25E+2")) == "125"

    # Reject binary float, bool, complex, NaN, Infinity, malformed, blank
    for bad in (1.5, True, 1 + 2j, "NaN", "sNaN", "Infinity", "-Infinity", "abc", "", "   "):
        assert parse_exact_decimal(bad).value is None

    # Bounds
    assert parse_exact_decimal("1" * (MAX_NUMERIC_STRING_LENGTH + 1)).error_code == "DECIMAL_OVERFLOW"
    assert parse_exact_decimal("1" * (MAX_SIGNIFICANT_DIGITS + 1)).error_code == "DECIMAL_OVERFLOW"
    assert parse_exact_decimal("0." + "1" * (MAX_SCALE + 1)).error_code == "DECIMAL_OVERFLOW"
    assert parse_exact_decimal(f"1e{MAX_EXPONENT + 1}").error_code == "DECIMAL_OVERFLOW"
    assert parse_exact_decimal(f"1e{MIN_EXPONENT - 1}").error_code == "DECIMAL_OVERFLOW"

    # Prices must be strictly positive (0 and -0 rejected)
    assert parse_price_decimal("0").error_code == "NON_POSITIVE_PRICE"
    assert parse_price_decimal("-0.00").error_code == "NON_POSITIVE_PRICE"
    assert parse_price_decimal("-5").error_code == "NON_POSITIVE_PRICE"
    assert parse_price_decimal("").error_code == "MISSING_OHLC_PRICE"


def test_precision_and_tick_size_mismatches_are_low_non_mutating() -> None:
    findings = check_precision_and_tick(
        Decimal("100.123"), price_precision=2, tick_size=Decimal("0.05")
    )
    codes = {code for code, _ in findings}
    assert codes == {"PRECISION_MISMATCH", "TICK_SIZE_MISMATCH"}


# ---------------------------------------------------------------------------
# 2. VolumeStatus semantics
# ---------------------------------------------------------------------------


def test_volume_status_distinctions() -> None:
    assert parse_volume_decimal("1500").volume_status == VolumeStatus.PRESENT
    zero_res = parse_volume_decimal("-0.00")
    assert (zero_res.value, zero_res.volume_status) == (Decimal("0"), VolumeStatus.ZERO)
    assert parse_volume_decimal(None, declares_no_volume=True).volume_status == VolumeStatus.DECLARED_NULL
    assert parse_volume_decimal(None, declares_no_volume=False).volume_status == VolumeStatus.MISSING_UPSTREAM
    assert parse_volume_decimal("", declares_no_volume=False).volume_status == VolumeStatus.MISSING_UPSTREAM
    assert parse_volume_decimal("-5").error_code == "INVALID_VOLUME"
    assert parse_volume_decimal("abc").error_code == "INVALID_VOLUME"


# ---------------------------------------------------------------------------
# 3. Timestamp normalization & daily-bar separation
# ---------------------------------------------------------------------------


def test_timestamp_parsing_strict_dst_and_no_implicit_utc() -> None:
    # UTC Z & offset
    r_z = parse_full_timestamp("2026-12-22T10:00:00Z")
    assert r_z.ts_utc == datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)
    r_off = parse_full_timestamp("2026-12-22T15:00:00+05:00")
    assert r_off.ts_utc == datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)

    # Naive with explicit timezone succeeds
    r_naive_ok = parse_full_timestamp("2026-12-22T15:00:00", source_timezone="Asia/Karachi")
    assert r_naive_ok.ts_utc == datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)

    # Naive without timezone fails closed (never assumes UTC)
    assert parse_full_timestamp("2026-12-22T15:00:00", source_timezone=None).error_code == "MISSING_SOURCE_TIMEZONE"

    # DST nonexistent (spring-forward US/Eastern 2026-03-08 02:30)
    assert (
        parse_full_timestamp("2026-03-08T02:30:00", source_timezone="America/New_York").error_code
        == "DST_AMBIGUOUS_OR_NONEXISTENT"
    )
    # DST ambiguous (fall-back US/Eastern 2026-11-01 01:30)
    assert (
        parse_full_timestamp("2026-11-01T01:30:00", source_timezone="America/New_York").error_code
        == "DST_AMBIGUOUS_OR_NONEXISTENT"
    )

    # Date-only flagged separately (no fabricated midnight)
    r_date = parse_full_timestamp("2026-12-22")
    assert r_date.is_date_only is True and r_date.ts_utc is None

    # Too long / invalid
    assert parse_full_timestamp("2" * (MAX_TIMESTAMP_STRING_LENGTH + 1)).error_code == "INVALID_TIMESTAMP"
    assert parse_full_timestamp("not-a-timestamp").error_code == "INVALID_TIMESTAMP"


def test_daily_date_only_bars_fail_closed_without_inventing_midnight() -> None:
    with pytest.raises(UnsupportedFrequencyError):
        normalize_daily_date_only_bar(
            "2026-12-22",
            frequency=Frequency.H1,
            source_timezone="Asia/Karachi",
            bar_label_convention=BarLabelConvention.OPEN,
        )

    # Unconfirmed convention -> ts_utc=None, UNCONFIRMED, no midnight invented
    unconf = normalize_daily_date_only_bar(
        "2026-12-22",
        frequency=Frequency.D1,
        source_timezone="Asia/Karachi",
        bar_label_convention=BarLabelConvention.UNCONFIRMED,
    )
    assert unconf.session_date == date(2026, 12, 22)
    assert unconf.ts_utc is None
    assert unconf.bar_convention_status == BarConventionStatus.UNCONFIRMED

    # Confirmed convention with explicit session time (no calendar_id required) -> deterministic UTC
    conf = normalize_daily_date_only_bar(
        "2026-12-22",
        frequency=Frequency.D1,
        source_timezone="Asia/Karachi",
        bar_label_convention=BarLabelConvention.OPEN,
        session_open_time=time(9, 30),
    )
    assert conf.bar_convention_status == BarConventionStatus.CONFIRMED
    assert conf.ts_utc == datetime(2026, 12, 22, 4, 30, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# 4. OHLCV geometry, duplicates, ordering, mixed aware/naive & dispositions
# ---------------------------------------------------------------------------


def test_geometry_duplicates_ordering_and_dispositions() -> None:
    ds_id = uuid.uuid4()
    acq = _make_acq(
        [
            _bar(1, "2026-12-21T00:00:00Z", "100", "105", "99", "102", "1000"),  # valid
            _bar(2, "2026-12-21T00:00:00Z", "100", "105", "99", "102", "1000"),  # exact dupe -> HIGH
            _bar(3, "2026-12-21T00:00:00Z", "101", "105", "99", "102", "1000"),  # conflicting dupe -> CRITICAL
            _bar(4, "2026-12-20T00:00:00Z", "100", "90", "110", "102", "1000"),   # out-of-order + low>high -> CRITICAL
            _bar(5, "2026-12-22T00:00:00Z", "100", "105", "99", "102", "0"),     # zero volume -> LOW warning
        ]
    )
    report = normalize_and_validate(acq, dataset_id=ds_id, checked_at=UTC_NOW)
    assert report.validation_result.outcome == ValidationOutcome.REJECTED
    assert report.validation_result.validator_version == VALIDATOR_VERSION
    assert report.accepted_count == 1
    assert report.quarantined_count == 1
    assert report.rejected_count == 2
    assert report.warning_count == 1
    # Incoming row order strictly preserved (no silent sorting or dropping!)
    assert [r.source_row_number for r in report.observations] == [1, 2, 3, 4, 5]
    codes = {i.rule_code for i in report.issues}
    assert {
        "DUPLICATE_TIMESTAMP",
        "CONFLICTING_DUPLICATE_TIMESTAMP",
        "OUT_OF_ORDER_TIMESTAMP",
        "OHLC_LOW_ABOVE_HIGH",
        "OHLC_HIGH_BELOW_BODY",
        "OHLC_LOW_ABOVE_BODY",
        "ZERO_VOLUME_BAR",
    }.issubset(codes)


def test_issue_collector_truncation_prevents_false_valid() -> None:
    vr_id = uuid.uuid4()
    collector = IssueCollector(validation_result_id=vr_id, max_issues_recorded=3)
    for idx in range(5):
        collector.add(
            severity=QualitySeverity.LOW,
            rule_code="ZERO_VOLUME_BAR",
            message="zero",
            row_number=idx + 1,
        )
    assert len(collector.issues) == 3
    assert collector.issues_truncated is True
    assert collector.total_issue_count == 5
    assert collector.low_count == 5
    assert collector.determine_outcome() == ValidationOutcome.QUARANTINED


# ---------------------------------------------------------------------------
# 5. Append-only revalidation & 5-gate analytical eligibility
# ---------------------------------------------------------------------------


def test_append_only_latest_selection_and_five_eligibility_gates() -> None:
    ds_id = uuid.uuid4()
    acq = _make_acq([_bar(1, "2026-12-22T00:00:00Z")])
    r_old = normalize_and_validate(
        acq, dataset_id=ds_id, checked_at=UTC_NOW - timedelta(minutes=5)
    ).validation_result
    r_new = normalize_and_validate(acq, dataset_id=ds_id, checked_at=UTC_NOW).validation_result
    assert select_latest_validation_result([r_old, r_new], dataset_id=ds_id) == r_new

    ok = evaluate_analytical_eligibility(
        latest_validation=r_new,
        bar_convention_status=BarConventionStatus.CONFIRMED,
        provider_code="user_csv",
        licence_status=LicenceStatus.CLEARED,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
    )
    assert ok.analytical_eligible is True

    # Any failed gate blocks eligibility
    blocked_unconf = evaluate_analytical_eligibility(
        latest_validation=r_new,
        bar_convention_status=BarConventionStatus.UNCONFIRMED,
        provider_code="user_csv",
        licence_status=LicenceStatus.CLEARED,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
    )
    assert blocked_unconf.analytical_eligible is False

    blocked_trunc = evaluate_analytical_eligibility(
        latest_validation=r_new,
        bar_convention_status=BarConventionStatus.CONFIRMED,
        provider_code="user_csv",
        licence_status=LicenceStatus.CLEARED,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        issues_truncated=True,
    )
    assert blocked_trunc.analytical_eligible is False


# ---------------------------------------------------------------------------
# 6. End-to-end integration with Step 2.3 CSV & Step 2.4 Synthetic providers
# ---------------------------------------------------------------------------


def test_end_to_end_csv_and_synthetic_providers() -> None:
    inst = Instrument(
        symbol="PSO",
        name="Pakistan State Oil",
        asset_class="equity",
        market="PSX",
        quote_currency="PKR",
        price_precision=2,
        tick_size=Decimal("0.05"),
    )

    # Step 2.4 Synthetic -> Step 2.5 Normalization/Validation
    synth_req = SyntheticGenerationRequest(
        mapping=_make_mapping(provider_code="synthetic_gbm", provider_symbol="SYNTH:PSO"),
        starting_price=100.0,
        mu_annual=0.05,
        sigma_annual=0.20,
        periods_per_year=252.0,
        n_bars=5,
        frequency=Frequency.D1,
        seed=42,
        start_ts_utc=UTC_NOW,
        generated_at=UTC_NOW,
    )
    synth_acq = SyntheticMarketDataProvider().generate_ohlcv(synth_req)
    synth_report = normalize_and_validate(synth_acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert synth_report.validation_result.outcome == ValidationOutcome.VALID
    assert synth_report.accepted_count == 5
    assert synth_report.observations[0].observation is not None
    assert synth_report.observations[0].observation.volume is None
    assert synth_report.observations[0].observation.volume_status == VolumeStatus.DECLARED_NULL

    # Step 2.3 CSV -> Step 2.5 Normalization/Validation (with precision/tick warning)
    raw_csv = b"Date,Open,High,Low,Close,Volume\n2026-12-22T10:00:00Z,100.123,105.00,99.00,102.00,500\n"
    csv_req = CsvAcquisitionRequest(
        raw_bytes=raw_csv,
        file_name="pso.csv",
        mapping=_make_mapping(),
        temporal_class=TemporalClass.HISTORICAL,
        frequency=Frequency.D1,
        source_timezone="UTC",
        bar_label_convention=BarLabelConvention.OPEN,
        bar_convention_status=BarConventionStatus.CONFIRMED,
        column_mapping=CsvColumnMapping(
            timestamp="Date", open="Open", high="High", low="Low", close="Close", volume="Volume"
        ),
        rights_attestation=CsvRightsAttestation(
            scope="internal_research_only", actor="owner", attested_at=UTC_NOW
        ),
        retrieved_at=UTC_NOW,
    )
    csv_acq = CsvMarketDataProvider().acquire_from_bytes(csv_req)
    csv_report = normalize_and_validate(
        csv_acq, dataset_id=uuid.uuid4(), instrument=inst, checked_at=UTC_NOW
    )
    assert csv_report.validation_result.outcome == ValidationOutcome.VALID
    assert csv_report.warning_count == 1
    assert csv_report.observations[0].observation is not None
    assert csv_report.observations[0].observation.open == Decimal("100.123")  # never silently rounded!


# ---------------------------------------------------------------------------
# 7. Step 2.5 acceptance remediation tests
# ---------------------------------------------------------------------------


def test_mixed_timezone_aware_and_naive_timestamps_rejected() -> None:
    acq = _make_acq(
        [
            _bar(1, "2026-12-21T10:00:00Z"),
            _bar(2, "2026-12-22T15:00:00"),
        ],
        source_timezone="Asia/Karachi",
    )
    report = normalize_and_validate(acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert report.validation_result.outcome == ValidationOutcome.REJECTED
    assert any(i.rule_code == "MIXED_TIMEZONE_AWARENESS" for i in report.issues)


def test_duplicate_source_row_number_rejected() -> None:
    acq = _make_acq(
        [
            _bar(1, "2026-12-21T00:00:00Z"),
            _bar(1, "2026-12-22T00:00:00Z"),
        ]
    )
    report = normalize_and_validate(acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert report.validation_result.outcome == ValidationOutcome.REJECTED
    assert report.observations[1].disposition == "rejected"
    assert "DUPLICATE_SOURCE_ROW_NUMBER" in report.observations[1].issue_codes


def test_gap_detection_runs_only_on_verified_synthetic_uniform_utc() -> None:
    # 1. Valid synthetic uniform-UTC series with genuine missing day -> INTERVAL_GAP
    synth_acq = _make_acq(
        [
            _bar(1, "2026-12-20T00:00:00Z"),
            _bar(2, "2026-12-22T00:00:00Z"),
        ],
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
        is_synthetic=True,
        declares_no_volume=True,
        source_metadata={"calendar_policy": "uniform_utc_no_exchange_calendar"},
    )
    synth_report = normalize_and_validate(synth_acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert any(i.rule_code == "INTERVAL_GAP" for i in synth_report.issues)

    # 2. Real-market CSV carrying same policy string -> MUST NOT trigger INTERVAL_GAP
    csv_acq = _make_acq(
        [
            _bar(1, "2026-12-20T00:00:00Z"),
            _bar(2, "2026-12-22T00:00:00Z"),
        ],
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        source_metadata={"calendar_policy": "uniform_utc_no_exchange_calendar"},
    )
    csv_report = normalize_and_validate(csv_acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert not any(i.rule_code == "INTERVAL_GAP" for i in csv_report.issues)

    # 3. Inconsistent synthetic classification (bypassed via model_copy) -> MUST NOT trigger
    bad_synth_acq = synth_acq.model_copy(
        update={
            "data_origin": DataOrigin.USER_CSV,
            "is_synthetic": True,
        }
    )
    bad_report = normalize_and_validate(bad_synth_acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW)
    assert not any(i.rule_code == "INTERVAL_GAP" for i in bad_report.issues)


def test_max_observations_configured_and_hard_cap_enforced() -> None:
    acq = _make_acq(
        [
            _bar(1, "2026-12-20T00:00:00Z"),
            _bar(2, "2026-12-21T00:00:00Z"),
            _bar(3, "2026-12-22T00:00:00Z"),
        ]
    )
    with pytest.raises(MalformedResponseError, match="max_observations"):
        normalize_and_validate(
            acq, dataset_id=uuid.uuid4(), checked_at=UTC_NOW, max_observations=2
        )
    with pytest.raises(ValueError, match="max_observations"):
        normalize_and_validate(
            acq,
            dataset_id=uuid.uuid4(),
            checked_at=UTC_NOW,
            max_observations=HARD_MAX_OBSERVATIONS + 1,
        )
