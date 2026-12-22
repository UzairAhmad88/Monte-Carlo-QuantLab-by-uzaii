"""Tier 2 pure round-trip mapper & schema-metadata tests (no live PG required)."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

import quantlab.api.db.models  # noqa: F401 - register all tables
from quantlab.api.db.base import QUANTLAB_SCHEMA, Base
from quantlab.api.db.mappers import (
    currency_pair_to_orm,
    currency_pair_to_schema,
    data_provider_to_orm,
    data_provider_to_schema,
    data_source_to_orm,
    data_source_to_schema,
    dataset_to_orm,
    dataset_to_schema,
    exchange_to_orm,
    exchange_to_schema,
    fx_rate_to_orm,
    fx_rate_to_schema,
    import_job_to_orm,
    import_job_to_schema,
    instrument_to_orm,
    instrument_to_schema,
    market_to_orm,
    market_to_schema,
    observation_to_orm,
    observation_to_schema,
    provenance_to_orm,
    provenance_to_schema,
    quality_issue_to_orm,
    quality_issue_to_schema,
    validation_result_to_orm,
    validation_result_to_schema,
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

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)
HASH_A = "a" * 64


def test_all_14_tables_registered_in_quantlab_schema() -> None:
    expected = {
        "exchanges",
        "markets",
        "instruments",
        "data_providers",
        "data_sources",
        "currency_pairs",
        "datasets",
        "ohlcv_observations",
        "fx_rates",
        "data_import_jobs",
        "validation_results",
        "validation_run_summaries",
        "data_quality_issues",
        "provenance_records",
    }
    actual_schemas = {t.schema for t in Base.metadata.tables.values()}
    actual_names = {t.name for t in Base.metadata.tables.values()}
    assert actual_schemas == {QUANTLAB_SCHEMA}
    assert actual_names == expected


def test_no_unconditional_unique_on_source_row_number_or_ts_utc() -> None:
    obs_table = Base.metadata.tables[f"{QUANTLAB_SCHEMA}.ohlcv_observations"]
    unconditional_uqs = [
        {c.name for c in uc.columns}
        for uc in obs_table.constraints
        if uc.__class__.__name__ == "UniqueConstraint"
    ]
    assert {"dataset_id", "source_row_number"} not in unconditional_uqs
    assert {"dataset_id", "ts_utc"} not in unconditional_uqs

    partial_uniques = {
        idx.name: idx
        for idx in obs_table.indexes
        if idx.unique and idx.dialect_options["postgresql"].get("where") is not None
    }
    assert "uq_ohlcv_observations_eligible_ts_utc" in partial_uniques
    assert "uq_ohlcv_observations_eligible_null_ts_session_date" in partial_uniques


def test_all_protected_foreign_keys_use_restrict() -> None:
    for table in Base.metadata.tables.values():
        for fk in table.foreign_keys:
            assert fk.ondelete == "RESTRICT", (
                f"FK {table.name}.{fk.parent.name} -> {fk.target_fullname} has ondelete={fk.ondelete!r}"
            )


def test_round_trip_all_domain_mappers() -> None:
    ex = Exchange(id=uuid4(), code="PSX", name="Pakistan Stock Exchange", timezone="Asia/Karachi", calendar_id="PSX")
    assert exchange_to_schema(exchange_to_orm(ex)) == ex

    mkt = Market(id=uuid4(), code="PSX_EQ", exchange_id=ex.id, trading_convention="T+2")
    assert market_to_schema(market_to_orm(mkt)) == mkt

    inst = Instrument(
        id=uuid4(),
        market_id=mkt.id,
        symbol="PSO",
        name="Pakistan State Oil",
        asset_class="equity",
        market="PSX_EQ",
        quote_currency="PKR",
        price_precision=2,
        tick_size=Decimal("0.01"),
        availability=AvailabilityStatus.ENABLED,
    )
    assert instrument_to_schema(instrument_to_orm(inst, id=inst.id, market_id=mkt.id), market_code="PSX_EQ") == inst

    prov = DataProvider(
        id=uuid4(),
        code="csv_upload",
        name="CSV Upload",
        default_origin=DataOrigin.USER_CSV,
        licence_status=LicenceStatus.CLEARED,
        requires_auth=False,
        rate_limit_spec=None,
    )
    assert data_provider_to_schema(data_provider_to_orm(prov)) == prov

    src = DataSource(
        id=uuid4(),
        provider_id=prov.id,
        instrument_id=inst.id,
        provider_symbol="PSO",
        source_timezone="Asia/Karachi",
        bar_label_convention=BarLabelConvention.CLOSE,
        bar_convention_status=BarConventionStatus.CONFIRMED,
    )
    assert data_source_to_schema(data_source_to_orm(src)) == src

    pair = CurrencyPair(id=uuid4(), base_currency="USD", quote_currency="PKR")
    assert currency_pair_to_schema(currency_pair_to_orm(pair)) == pair

    ds = Dataset(
        id=uuid4(),
        parent_dataset_id=None,
        version_number=1,
        instrument_id=inst.id,
        provider_id=prov.id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        frequency=Frequency.D1,
        adjustment_method=AdjustmentMethod.RAW,
        quote_currency="PKR",
        effective_source_timezone="Asia/Karachi",
        effective_calendar_id="PSX",
        effective_bar_label_convention=BarLabelConvention.CLOSE,
        effective_bar_convention_status=BarConventionStatus.CONFIRMED,
        content_hash=HASH_A,
        retrieved_at=UTC_NOW,
    )
    assert dataset_to_schema(dataset_to_orm(ds)) == ds

    obs = OhlcvObservation(
        id=uuid4(),
        dataset_id=ds.id,
        source_row_number=1,
        ts_utc=None,
        session_date=date(2026, 12, 22),
        source_timestamp="2026-12-22",
        source_tz="Asia/Karachi",
        open=Decimal("12345678901234567890.12345678"),
        high=Decimal("12345678901234567891.12345678"),
        low=Decimal("12345678901234567889.12345678"),
        close=Decimal("12345678901234567890.87654321"),
        volume=None,
        volume_status=VolumeStatus.DECLARED_NULL,
    )
    obs_orm = observation_to_orm(obs, disposition="quarantined", issue_codes=("DAILY_CONVENTION_UNCONFIRMED",))
    assert obs_orm.disposition == "quarantined"
    assert obs_orm.issue_codes == ["DAILY_CONVENTION_UNCONFIRMED"]
    assert observation_to_schema(obs_orm) == obs

    fx = FxRate(
        id=uuid4(),
        dataset_id=ds.id,
        currency_pair_id=pair.id,
        ts_utc=UTC_NOW,
        source_timestamp="2026-12-22T10:00:00Z",
        source_tz="UTC",
        rate=Decimal("278.500000000000000001"),
        is_inverted=False,
    )
    assert fx_rate_to_schema(fx_rate_to_orm(fx)) == fx

    job = DataImportJob(
        id=uuid4(),
        dataset_id=None,
        provider_id=prov.id,
        status=ImportJobStatus.PENDING,
        file_name="pso.csv",
        file_hash=HASH_A,
        rows_received=0,
        rows_accepted=0,
        rows_rejected=0,
        idempotency_key="req-1",
        created_at=UTC_NOW,
    )
    assert import_job_to_schema(import_job_to_orm(job)) == job

    vr = ValidationResult(
        id=uuid4(),
        dataset_id=ds.id,
        validator_version="1.0.0",
        outcome=ValidationOutcome.VALID,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=1,
        checked_at=UTC_NOW,
    )
    assert validation_result_to_schema(validation_result_to_orm(vr)) == vr

    issue = DataQualityIssue(
        id=uuid4(),
        validation_result_id=vr.id,
        severity=QualitySeverity.LOW,
        rule_code="PRECISION_MISMATCH",
        row_number=1,
        field_name="open",
        message="Extra decimal place preserved.",
        raw_value="100.123",
    )
    assert quality_issue_to_schema(quality_issue_to_orm(issue)) == issue

    pr = ProvenanceRecord(
        id=uuid4(),
        dataset_id=ds.id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=prov.id,
        source_reference="upload:pso.csv",
        rights_attested_at=UTC_NOW,
        rights_attestation_scope="internal_research_only",
        rights_attestation_actor="actor-1",
        content_hash=HASH_A,
        created_at=UTC_NOW,
    )
    assert provenance_to_schema(provenance_to_orm(pr)) == pr


def test_observation_mapper_rejects_invalid_disposition() -> None:
    obs = OhlcvObservation(
        id=uuid4(),
        dataset_id=uuid4(),
        source_row_number=1,
        ts_utc=UTC_NOW,
        source_timestamp="2026-12-22T10:00:00Z",
        open=Decimal(100),
        high=Decimal(101),
        low=Decimal(99),
        close=Decimal("100.5"),
        volume=Decimal(0),
        volume_status=VolumeStatus.ZERO,
    )
    with pytest.raises(ValueError, match="Invalid observation disposition"):
        observation_to_orm(obs, disposition="unknown")


def test_persist_validated_dataset_flushes_parents_before_dependents() -> None:
    """Regression test: parent Dataset and ValidationResult must flush before FKs."""
    from unittest.mock import MagicMock, patch

    from quantlab.api.services.market_data_persistence import MarketDataPersistenceService
    from quantlab.market_data.normalization.service import NormalizationAndValidationReport

    events: list[str] = []
    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session
    mock_session.__exit__.return_value = False
    mock_session.begin.return_value.__enter__.return_value = None
    mock_session.begin.return_value.__exit__.return_value = False

    def _record_add(obj: object) -> None:
        events.append(f"add:{type(obj).__name__}")

    mock_session.add.side_effect = _record_add
    mock_session.flush.side_effect = lambda: events.append("flush")
    mock_factory = MagicMock(return_value=mock_session)

    ds_id, vr_id, prov_id, inst_id, job_id = uuid4(), uuid4(), uuid4(), uuid4(), uuid4()
    ds = Dataset(
        id=ds_id,
        parent_dataset_id=None,
        version_number=1,
        instrument_id=inst_id,
        provider_id=prov_id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        frequency=Frequency.D1,
        adjustment_method=AdjustmentMethod.RAW,
        quote_currency="PKR",
        effective_source_timezone="UTC",
        effective_calendar_id="PSX",
        effective_bar_label_convention=BarLabelConvention.OPEN,
        effective_bar_convention_status=BarConventionStatus.CONFIRMED,
        content_hash=HASH_A,
        retrieved_at=UTC_NOW,
    )
    pr = ProvenanceRecord(
        id=uuid4(),
        dataset_id=ds_id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=prov_id,
        source_reference="test:flush-order",
        content_hash=HASH_A,
        created_at=UTC_NOW,
    )
    vr = ValidationResult(
        id=vr_id,
        dataset_id=ds_id,
        validator_version="1.0.0",
        outcome=ValidationOutcome.VALID,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        checked_at=UTC_NOW,
    )
    report = NormalizationAndValidationReport(
        dataset_id=ds_id,
        validation_result=vr,
        issues=(),
        issues_truncated=False,
        total_issue_count=0,
        observations=(),
        accepted_count=0,
        warning_count=0,
        quarantined_count=0,
        rejected_count=0,
        effective_bar_convention_status=BarConventionStatus.CONFIRMED,
    )

    svc = MarketDataPersistenceService(mock_factory, clock=lambda: UTC_NOW)
    with (
        patch(
            "quantlab.api.services.market_data_persistence.ImportJobRepository.try_claim",
            return_value=True,
        ),
        patch(
            "quantlab.api.services.market_data_persistence.ImportJobRepository.finalize_with_dataset",
            return_value=True,
        ),
        patch(
            "quantlab.api.services.market_data_persistence.ObservationRepository.bulk_insert",
            return_value=0,
        ),
        patch(
            "quantlab.api.services.market_data_persistence.ValidationRepository.bulk_insert_issues",
            return_value=0,
        ),
    ):
        svc.persist_validated_dataset(job_id=job_id, dataset=ds, provenance=pr, report=report)

    assert events == [
        "add:DatasetModel",
        "flush",
        "add:ProvenanceRecordModel",
        "add:ValidationResultModel",
        "flush",
        "add:ValidationRunSummaryModel",
    ]
