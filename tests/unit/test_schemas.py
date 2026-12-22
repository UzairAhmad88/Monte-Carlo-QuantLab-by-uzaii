"""Zero-infrastructure unit tests for canonical Phase 2 schemas (Step 2.1)."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

import pytest
from pydantic import ValidationError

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
    DataSource,
    Dataset,
    Exchange,
    Frequency,
    FxRate,
    HistoricalTimeSeries,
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
    resolve_legacy_data_kind,
)

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)
VALID_HASH = "a" * 64


def _make_dataset(**overrides: object) -> Dataset:
    data: dict[str, object] = {
        "id": uuid.uuid4(),
        "version_number": 1,
        "instrument_id": uuid.uuid4(),
        "provider_id": uuid.uuid4(),
        "data_origin": DataOrigin.USER_CSV,
        "temporal_class": TemporalClass.HISTORICAL,
        "is_synthetic": False,
        "frequency": Frequency.D1,
        "adjustment_method": AdjustmentMethod.RAW,
        "quote_currency": "PKR",
        "effective_source_timezone": "Asia/Karachi",
        "effective_calendar_id": "PSX",
        "effective_bar_label_convention": BarLabelConvention.CLOSE,
        "effective_bar_convention_status": BarConventionStatus.CONFIRMED,
        "content_hash": VALID_HASH,
        "retrieved_at": UTC_NOW,
    }
    data.update(overrides)
    return Dataset(**data)


def _make_observation(**overrides: object) -> OhlcvObservation:
    data: dict[str, object] = {
        "id": uuid.uuid4(),
        "dataset_id": uuid.uuid4(),
        "source_row_number": 1,
        "ts_utc": UTC_NOW,
        "session_date": date(2026, 12, 22),
        "source_timestamp": "2026-12-22T15:00:00+05:00",
        "source_tz": "Asia/Karachi",
        "open": Decimal("100.50"),
        "high": Decimal("105.00"),
        "low": Decimal("99.00"),
        "close": Decimal("102.25"),
        "volume": Decimal("12500"),
        "volume_status": VolumeStatus.PRESENT,
    }
    data.update(overrides)
    return OhlcvObservation(**data)


# ---------------------------------------------------------------------------
# 1. Valid construction of all 14 canonical entities
# ---------------------------------------------------------------------------


def test_all_14_canonical_entities_valid_construction() -> None:
    ex_id, mkt_id, inst_id, prov_id, ds_id, vr_id, pair_id = (
        uuid.uuid4() for _ in range(7)
    )

    ex = Exchange(
        id=ex_id, code="PSX", name="Pakistan Stock Exchange", timezone="Asia/Karachi", calendar_id="PSX"
    )
    mkt = Market(id=mkt_id, code="PSX_EQ", exchange_id=ex.id, trading_convention="T+2")
    inst = Instrument(
        symbol="PSO",
        name="Pakistan State Oil",
        asset_class="equity",
        market="PSX",
        quote_currency="pkr",
        exchange_timezone="Asia/Karachi",
        calendar_id="PSX",
        provider_symbol="PSO",
        id=inst_id,
        market_id=mkt.id,
        price_precision=2,
        tick_size=Decimal("0.01"),
        availability=AvailabilityStatus.PENDING_LICENCE,
    )
    assert inst.quote_currency == "PKR"

    prov = DataProvider(
        id=prov_id,
        code="csv_upload",
        name="User CSV Upload",
        default_origin=DataOrigin.USER_CSV,
        licence_status=LicenceStatus.NOT_REQUIRED,
        requires_auth=False,
    )
    src = DataSource(
        id=uuid.uuid4(),
        provider_id=prov.id,
        instrument_id=inst_id,
        provider_symbol="PSO",
        source_timezone="Asia/Karachi",
        bar_label_convention=BarLabelConvention.UNCONFIRMED,
        bar_convention_status=BarConventionStatus.UNCONFIRMED,
    )
    ds = _make_dataset(id=ds_id, instrument_id=inst_id, provider_id=prov.id)
    bar = _make_observation(dataset_id=ds.id)
    hts = HistoricalTimeSeries(
        dataset_id=ds.id,
        instrument_id=inst_id,
        data_origin=ds.data_origin,
        temporal_class=ds.temporal_class,
        is_synthetic=ds.is_synthetic,
        current_data_status=ValidationOutcome.VALID,
        analytical_eligible=True,
        bars=(bar,),
    )
    pair = CurrencyPair(id=pair_id, base_currency="usd", quote_currency="pkr")
    assert (pair.base_currency, pair.quote_currency) == ("USD", "PKR")

    fx = FxRate(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        currency_pair_id=pair.id,
        ts_utc=UTC_NOW,
        source_timestamp="2026-12-22T10:00:00Z",
        source_tz="UTC",
        rate=Decimal("278.50"),
    )
    job = DataImportJob(
        id=uuid.uuid4(),
        dataset_id=None,
        provider_id=prov.id,
        status=ImportJobStatus.PENDING,
        file_name="pso.csv",
        file_hash=VALID_HASH,
        rows_received=10,
        rows_accepted=0,
        rows_rejected=0,
        idempotency_key="idem-1",
        created_at=UTC_NOW,
    )
    vr = ValidationResult(
        id=vr_id,
        dataset_id=ds.id,
        validator_version="0.1.0",
        outcome=ValidationOutcome.VALID,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        checked_at=UTC_NOW,
    )
    issue = DataQualityIssue(
        id=uuid.uuid4(),
        validation_result_id=vr.id,
        severity=QualitySeverity.HIGH,
        rule_code="OUT_OF_ORDER_TIMESTAMP",
        row_number=2,
        field_name="ts_utc",
        message="Timestamp precedes previous row.",
        raw_value="2026-12-21T00:00:00Z",
    )
    prov_rec = ProvenanceRecord(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=prov.id,
        source_reference="upload:pso.csv",
        rights_attested_at=UTC_NOW,
        rights_attestation_scope="internal_research_only",
        rights_attestation_actor="owner",
        content_hash=VALID_HASH,
        created_at=UTC_NOW,
    )

    assert len([ex, mkt, inst, prov, src, ds, bar, hts, pair, fx, job, vr, issue, prov_rec]) == 14
    assert "max_staleness_hours" not in FxRate.model_fields
    assert "data_kind" not in Dataset.model_fields
    assert "data_kind" not in ProvenanceRecord.model_fields


# ---------------------------------------------------------------------------
# 2. Backward compatibility of 8-field Instrument
# ---------------------------------------------------------------------------


def test_instrument_8_field_backward_compatibility() -> None:
    inst = Instrument(
        symbol="PSO",
        name="Pakistan State Oil",
        asset_class="equity",
        market="PSX",
        quote_currency="PKR",
        exchange_timezone=None,
        calendar_id=None,
        provider_symbol=None,
    )
    assert inst.id is None
    assert inst.market_id is None
    assert inst.price_precision is None
    assert inst.tick_size is None
    assert inst.availability == AvailabilityStatus.PENDING_LICENCE


# ---------------------------------------------------------------------------
# 3. Required-field & invalid-enum failures
# ---------------------------------------------------------------------------


def test_required_fields_and_invalid_enums_rejected() -> None:
    with pytest.raises(ValidationError):
        Exchange(id=uuid.uuid4(), code="PSX")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        _make_dataset(data_origin="unknown_origin")

    with pytest.raises(ValidationError):
        _make_dataset(temporal_class="realtime")

    with pytest.raises(ValidationError):
        _make_observation(volume_status="maybe_null")

    with pytest.raises(ValidationError):
        DataQualityIssue(
            id=uuid.uuid4(),
            validation_result_id=uuid.uuid4(),
            severity="BLOCKER",  # type: ignore[arg-type]
            rule_code="R1",
            message="bad severity",
        )


# ---------------------------------------------------------------------------
# 4. Data classification invariants & legacy data_kind
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("origin", "temporal", "is_synth"),
    [
        (DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, True),
        (DataOrigin.USER_CSV, TemporalClass.HISTORICAL, False),
        (DataOrigin.USER_CSV, TemporalClass.DELAYED, False),
        (DataOrigin.USER_CSV, TemporalClass.LIVE, False),
        (DataOrigin.PROVIDER_API, TemporalClass.HISTORICAL, False),
        (DataOrigin.PROVIDER_API, TemporalClass.DELAYED, False),
        (DataOrigin.PROVIDER_API, TemporalClass.LIVE, False),
        (DataOrigin.LICENSED_VENDOR, TemporalClass.HISTORICAL, False),
        (DataOrigin.LICENSED_VENDOR, TemporalClass.DELAYED, False),
        (DataOrigin.LICENSED_VENDOR, TemporalClass.LIVE, False),
    ],
)
def test_valid_classification_combinations(
    origin: DataOrigin, temporal: TemporalClass, is_synth: bool
) -> None:
    ds = _make_dataset(data_origin=origin, temporal_class=temporal, is_synthetic=is_synth)
    assert ds.legacy_data_kind == ("synthetic" if is_synth else None)


@pytest.mark.parametrize(
    ("origin", "temporal", "is_synth"),
    [
        # Synthetic origin contradictions
        (DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, False),
        (DataOrigin.SYNTHETIC, TemporalClass.HISTORICAL, True),
        (DataOrigin.SYNTHETIC, TemporalClass.DELAYED, True),
        (DataOrigin.SYNTHETIC, TemporalClass.LIVE, True),
        # Non-synthetic origin contradictions
        (DataOrigin.USER_CSV, TemporalClass.HISTORICAL, True),
        (DataOrigin.USER_CSV, TemporalClass.NOT_APPLICABLE, False),
        (DataOrigin.PROVIDER_API, TemporalClass.NOT_APPLICABLE, False),
        (DataOrigin.LICENSED_VENDOR, TemporalClass.NOT_APPLICABLE, False),
        (DataOrigin.PROVIDER_API, TemporalClass.LIVE, True),
    ],
)
def test_invalid_classification_combinations_rejected(
    origin: DataOrigin, temporal: TemporalClass, is_synth: bool
) -> None:
    with pytest.raises(ValidationError):
        _make_dataset(data_origin=origin, temporal_class=temporal, is_synthetic=is_synth)


def test_missing_temporal_class_rejected_for_non_synthetic() -> None:
    with pytest.raises(ValidationError):
        Dataset(
            id=uuid.uuid4(),
            version_number=1,
            instrument_id=uuid.uuid4(),
            provider_id=uuid.uuid4(),
            data_origin=DataOrigin.USER_CSV,
            is_synthetic=False,
            frequency=Frequency.D1,
            adjustment_method=AdjustmentMethod.RAW,
            quote_currency="PKR",
            effective_source_timezone="Asia/Karachi",
            effective_calendar_id="PSX",
            effective_bar_label_convention=BarLabelConvention.CLOSE,
            effective_bar_convention_status=BarConventionStatus.CONFIRMED,
            content_hash=VALID_HASH,
            retrieved_at=UTC_NOW,
        )  # type: ignore[call-arg]


def test_resolve_legacy_data_kind_semantics() -> None:
    # 1. Valid mappings for all 5 legacy labels
    assert resolve_legacy_data_kind("synthetic") == (
        DataOrigin.SYNTHETIC,
        TemporalClass.NOT_APPLICABLE,
        True,
    )
    assert resolve_legacy_data_kind(
        "synthetic",
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
    ) == (DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, True)

    for temporal in (TemporalClass.HISTORICAL, TemporalClass.DELAYED, TemporalClass.LIVE):
        assert resolve_legacy_data_kind(
            "user_supplied",
            data_origin=DataOrigin.USER_CSV,
            temporal_class=temporal,
        ) == (DataOrigin.USER_CSV, temporal, False)

    for label, expected_temporal in (
        ("historical", TemporalClass.HISTORICAL),
        ("delayed", TemporalClass.DELAYED),
        ("live", TemporalClass.LIVE),
    ):
        for origin in (DataOrigin.USER_CSV, DataOrigin.PROVIDER_API, DataOrigin.LICENSED_VENDOR):
            assert resolve_legacy_data_kind(
                label, data_origin=origin, temporal_class=expected_temporal
            ) == (origin, expected_temporal, False)

    # 2. Missing required metadata
    for ambiguous in ("user_supplied", "historical", "delayed", "live"):
        with pytest.raises(ValueError, match="Ambiguous legacy data_kind"):
            resolve_legacy_data_kind(ambiguous)
        with pytest.raises(ValueError, match="Ambiguous legacy data_kind"):
            resolve_legacy_data_kind(ambiguous, data_origin=DataOrigin.USER_CSV)
        with pytest.raises(ValueError, match="Ambiguous legacy data_kind"):
            resolve_legacy_data_kind(ambiguous, temporal_class=TemporalClass.HISTORICAL)

    # 3. Wrong origin / synthetic contradictions
    with pytest.raises(ValueError, match="conflicts with data_origin"):
        resolve_legacy_data_kind("synthetic", data_origin=DataOrigin.USER_CSV)
    with pytest.raises(ValueError, match="conflicts with temporal_class"):
        resolve_legacy_data_kind("synthetic", temporal_class=TemporalClass.HISTORICAL)
    with pytest.raises(ValueError, match="requires data_origin='user_csv'"):
        resolve_legacy_data_kind(
            "user_supplied",
            data_origin=DataOrigin.PROVIDER_API,
            temporal_class=TemporalClass.HISTORICAL,
        )
    with pytest.raises(ValueError, match="requires data_origin='user_csv'"):
        resolve_legacy_data_kind(
            "user_supplied",
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
        )
    for label, expected_temporal in (
        ("historical", TemporalClass.HISTORICAL),
        ("delayed", TemporalClass.DELAYED),
        ("live", TemporalClass.LIVE),
    ):
        with pytest.raises(ValueError, match="conflicts with data_origin='synthetic'"):
            resolve_legacy_data_kind(
                label, data_origin=DataOrigin.SYNTHETIC, temporal_class=expected_temporal
            )

    # 4. Wrong temporal class
    with pytest.raises(ValueError, match="explicit applicable temporal_class"):
        resolve_legacy_data_kind(
            "user_supplied",
            data_origin=DataOrigin.USER_CSV,
            temporal_class=TemporalClass.NOT_APPLICABLE,
        )
    with pytest.raises(ValueError, match="requires temporal_class='historical'"):
        resolve_legacy_data_kind(
            "historical", data_origin=DataOrigin.PROVIDER_API, temporal_class=TemporalClass.LIVE
        )
    with pytest.raises(ValueError, match="requires temporal_class='delayed'"):
        resolve_legacy_data_kind(
            "delayed", data_origin=DataOrigin.PROVIDER_API, temporal_class=TemporalClass.HISTORICAL
        )
    with pytest.raises(ValueError, match="requires temporal_class='live'"):
        resolve_legacy_data_kind(
            "live", data_origin=DataOrigin.PROVIDER_API, temporal_class=TemporalClass.DELAYED
        )

    # 5. Unknown label
    with pytest.raises(ValueError, match="Unknown legacy data_kind"):
        resolve_legacy_data_kind("magic_feed")


# ---------------------------------------------------------------------------
# 5. Decimal precision, positivity, finiteness & OHLCV geometry boundary
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_price", [0, -1, Decimal("0"), Decimal("-0.01"), "NaN", "Infinity", "-Infinity", "abc", True, 1 + 2j])
def test_invalid_prices_rejected(bad_price: object) -> None:
    with pytest.raises(ValidationError):
        _make_observation(open=bad_price)


@pytest.mark.parametrize("bad_rate", [0, -5, Decimal("NaN"), Decimal("Infinity"), "not-a-num", False])
def test_invalid_fx_rate_rejected(bad_rate: object) -> None:
    with pytest.raises(ValidationError):
        FxRate(
            id=uuid.uuid4(),
            dataset_id=uuid.uuid4(),
            currency_pair_id=uuid.uuid4(),
            ts_utc=UTC_NOW,
            source_timestamp="2026-12-22T10:00:00Z",
            rate=bad_rate,  # type: ignore[arg-type]
        )


def test_decimal_precision_preserved_and_currency_pair_distinct() -> None:
    bar = _make_observation(open="123.4567890123456789")
    assert bar.open == Decimal("123.4567890123456789")

    pair = CurrencyPair(id=uuid.uuid4(), base_currency="USDT", quote_currency="USD")
    assert pair.base_currency != pair.quote_currency

    with pytest.raises(ValidationError):
        CurrencyPair(id=uuid.uuid4(), base_currency="USD", quote_currency="usd")


def test_questionable_ohlcv_geometry_remains_representable() -> None:
    # Step 2.1 MUST NOT reject high < low or high < max(open, close);
    # Step 2.5 data-quality validation owns bar-geometry checks.
    bar = _make_observation(
        open=Decimal("105.00"),
        high=Decimal("90.00"),
        low=Decimal("110.00"),
        close=Decimal("100.00"),
    )
    assert bar.high < bar.low
    assert bar.high < max(bar.open, bar.close)
    assert bar.low > min(bar.open, bar.close)


# ---------------------------------------------------------------------------
# 6. Nullable volume & volume_status consistency
# ---------------------------------------------------------------------------


def test_volume_status_consistency() -> None:
    assert _make_observation(volume=None, volume_status=VolumeStatus.DECLARED_NULL).volume is None
    assert _make_observation(volume=None, volume_status=VolumeStatus.MISSING_UPSTREAM).volume is None
    assert _make_observation(volume=Decimal("0"), volume_status=VolumeStatus.ZERO).volume == Decimal("0")
    assert _make_observation(volume=Decimal("42.5"), volume_status=VolumeStatus.PRESENT).volume == Decimal("42.5")

    with pytest.raises(ValidationError):
        _make_observation(volume=None, volume_status=VolumeStatus.PRESENT)
    with pytest.raises(ValidationError):
        _make_observation(volume=Decimal("0"), volume_status=VolumeStatus.PRESENT)
    with pytest.raises(ValidationError):
        _make_observation(volume=Decimal("10"), volume_status=VolumeStatus.ZERO)
    with pytest.raises(ValidationError):
        _make_observation(volume=Decimal("10"), volume_status=VolumeStatus.DECLARED_NULL)
    with pytest.raises(ValidationError):
        _make_observation(volume=Decimal("-1"), volume_status=VolumeStatus.PRESENT)
    with pytest.raises(ValidationError):
        _make_observation(volume=Decimal("Infinity"), volume_status=VolumeStatus.PRESENT)


# ---------------------------------------------------------------------------
# 7. Timestamp preservation, timezone & unconfirmed daily bar convention
# ---------------------------------------------------------------------------


def test_timestamps_and_timezones() -> None:
    raw = "2026-12-22"
    bar = _make_observation(ts_utc=None, source_timestamp=raw, session_date=date(2026, 12, 22))
    assert bar.source_timestamp == raw
    assert bar.ts_utc is None

    # Naive ts_utc rejected
    with pytest.raises(ValidationError):
        _make_observation(ts_utc=datetime(2026, 12, 22, 10, 0, 0))

    # Non-UTC offset rejected for ts_utc
    with pytest.raises(ValidationError):
        _make_observation(ts_utc=datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone(timedelta(hours=5))))

    # Invalid IANA timezone rejected
    with pytest.raises(ValidationError):
        _make_observation(source_tz="Mars/Olympus_Mons")

    with pytest.raises(ValidationError):
        _make_dataset(effective_source_timezone="Not/A_Zone")


# ---------------------------------------------------------------------------
# 8. Frozen immutability, SHA-256 content hash, counters & eligibility
# ---------------------------------------------------------------------------


def test_frozen_models_reject_mutation() -> None:
    ds = _make_dataset()
    bar = _make_observation(dataset_id=ds.id)
    vr = ValidationResult(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        validator_version="0.1.0",
        outcome=ValidationOutcome.QUARANTINED,
        critical_count=0,
        high_count=1,
        medium_count=0,
        low_count=0,
        checked_at=UTC_NOW,
    )
    issue = DataQualityIssue(
        id=uuid.uuid4(),
        validation_result_id=vr.id,
        severity=QualitySeverity.HIGH,
        rule_code="HIGH_LT_LOW",
        message="high < low",
    )
    prov = ProvenanceRecord(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        data_origin=ds.data_origin,
        temporal_class=ds.temporal_class,
        is_synthetic=ds.is_synthetic,
        provider_id=ds.provider_id,
        source_reference="csv:1",
        content_hash=VALID_HASH,
        created_at=UTC_NOW,
    )

    for obj, field, val in [
        (ds, "version_number", 2),
        (bar, "close", Decimal("1.0")),
        (vr, "outcome", ValidationOutcome.VALID),
        (issue, "message", "rewritten"),
        (prov, "source_reference", "rewritten"),
    ]:
        with pytest.raises(ValidationError):
            setattr(obj, field, val)


@pytest.mark.parametrize("bad_hash", ["abc", "z" * 64, "a" * 63, "a" * 65])
def test_content_hash_validation(bad_hash: str) -> None:
    with pytest.raises(ValidationError):
        _make_dataset(content_hash=bad_hash)


def test_positive_counters_and_eligibility_guard() -> None:
    with pytest.raises(ValidationError):
        _make_dataset(version_number=0)
    with pytest.raises(ValidationError):
        _make_observation(source_row_number=0)
    with pytest.raises(ValidationError):
        DataQualityIssue(
            id=uuid.uuid4(),
            validation_result_id=uuid.uuid4(),
            severity=QualitySeverity.LOW,
            rule_code="R",
            row_number=0,
            message="bad row",
        )
    with pytest.raises(ValidationError):
        HistoricalTimeSeries(
            dataset_id=uuid.uuid4(),
            instrument_id=uuid.uuid4(),
            data_origin=DataOrigin.USER_CSV,
            temporal_class=TemporalClass.HISTORICAL,
            is_synthetic=False,
            current_data_status=ValidationOutcome.QUARANTINED,
            analytical_eligible=True,
        )
    # DataImportJob completed_at cannot precede created_at
    with pytest.raises(ValidationError):
        DataImportJob(
            id=uuid.uuid4(),
            provider_id=uuid.uuid4(),
            status=ImportJobStatus.COMPLETED,
            rows_received=1,
            rows_accepted=1,
            rows_rejected=0,
            created_at=UTC_NOW,
            completed_at=UTC_NOW - timedelta(seconds=1),
        )
