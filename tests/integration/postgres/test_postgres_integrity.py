"""Tier 3 real PostgreSQL 16 integration tests (gated by ``TEST_DATABASE_URL``).

SQLite is intentionally NEVER used here because SQLite cannot verify PostgreSQL
triggers, role privileges, ``NUMERIC(64,18)`` precision/NaN checks, partial unique
indexes, or concurrent claim semantics.

Required environment variables to execute:
- ``TEST_DATABASE_URL``: disposable PostgreSQL 16 database URL (migrator/admin role).
- ``TEST_APP_DATABASE_URL`` (optional): non-owner ``quantlab_app`` role URL to prove
  runtime least-privilege enforcement.
"""

import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import sessionmaker

from alembic import command
from quantlab.api.db.base import QUANTLAB_SCHEMA
from quantlab.api.db.models import DataImportJobModel
from quantlab.api.services.historical_retrieval import HistoricalRetrievalService
from quantlab.api.services.market_data_persistence import (
    MarketDataPersistenceService,
    PersistenceWorkflowError,
)
from quantlab.market_data.normalization.service import (
    NormalizationAndValidationReport,
    NormalizedObservationRecord,
)
from quantlab.schemas import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Dataset,
    Frequency,
    ImportJobStatus,
    OhlcvObservation,
    ProvenanceRecord,
    TemporalClass,
    ValidationOutcome,
    ValidationResult,
    VolumeStatus,
)

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "").strip()
TEST_APP_DB_URL = os.getenv("TEST_APP_DATABASE_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not TEST_DB_URL,
    reason="TEST_DATABASE_URL not set; real PostgreSQL 16 required for Tier 3 tests.",
)

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)
HASH_A = "a" * 64


@pytest.fixture(scope="module")
def pg_engine():
    cfg = Config("alembic.ini")
    os.environ["MIGRATION_DATABASE_URL"] = TEST_DB_URL
    command.upgrade(cfg, "head")
    eng = create_engine(TEST_DB_URL, pool_pre_ping=True, future=True)
    set_role = os.getenv("MIGRATION_SET_ROLE", "").strip()
    if set_role:
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", set_role):
            raise ValueError(f"Invalid MIGRATION_SET_ROLE identifier: {set_role!r}")

        @event.listens_for(eng, "connect")
        def _set_role_on_connect(dbapi_conn, _conn_record) -> None:
            with dbapi_conn.cursor() as cur:
                cur.execute(f"SET ROLE {set_role}")
            dbapi_conn.commit()

    yield eng
    eng.dispose()


def test_schema_tables_and_alembic_head_persisted(pg_engine) -> None:
    expected_tables = {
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
    with pg_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = :schema AND table_type = 'BASE TABLE'"
            ),
            {"schema": QUANTLAB_SCHEMA},
        ).scalars().all()
        actual_tables = set(rows)
        missing = expected_tables - actual_tables
        assert not missing, f"Missing tables in {QUANTLAB_SCHEMA}: {sorted(missing)}"

        version = conn.execute(
            text(f"SELECT version_num FROM {QUANTLAB_SCHEMA}.alembic_version")
        ).scalar_one()
        assert version == "0004_fx_rate_audit_cols"


@pytest.fixture(scope="module")
def seed_refs(pg_engine):
    ex_id, mkt_id, inst_id, prov_id = uuid4(), uuid4(), uuid4(), uuid4()
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.exchanges (id, code, name, timezone, calendar_id) "
                "VALUES (:id, :code, 'PSX', 'Asia/Karachi', 'PSX')"
            ),
            {"id": ex_id, "code": f"PSX_{ex_id.hex[:6]}"},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.markets (id, code, exchange_id, trading_convention) "
                "VALUES (:id, :code, :ex_id, 'T+2')"
            ),
            {"id": mkt_id, "code": f"MKT_{mkt_id.hex[:6]}", "ex_id": ex_id},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.instruments "
                "(id, symbol, name, asset_class, market_id, quote_currency, availability) "
                "VALUES (:id, 'PSO', 'PSO', 'equity', :mkt_id, 'PKR', 'enabled')"
            ),
            {"id": inst_id, "mkt_id": mkt_id},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.data_providers "
                "(id, code, name, default_origin, licence_status, requires_auth) "
                "VALUES (:id, :code, 'CSV', 'user_csv', 'cleared', false)"
            ),
            {"id": prov_id, "code": f"csv_{prov_id.hex[:6]}"},
        )
    return {"inst_id": inst_id, "prov_id": prov_id}


def test_decimal_64_18_exact_round_trip_and_nan_rejected(pg_engine, seed_refs) -> None:
    session_factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    svc = MarketDataPersistenceService(session_factory, clock=lambda: UTC_NOW)
    reg = svc.register_import_job(provider_id=seed_refs["prov_id"])
    ds_id, vr_id, obs_id = uuid4(), uuid4(), uuid4()

    big_price = Decimal(9999999999999999999999999999000000000000000000)
    fine_price = Decimal("0.000000000000000001")
    ds = Dataset(
        id=ds_id,
        version_number=1,
        instrument_id=seed_refs["inst_id"],
        provider_id=seed_refs["prov_id"],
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
    prov = ProvenanceRecord(
        id=uuid4(),
        dataset_id=ds_id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=seed_refs["prov_id"],
        source_reference="test:decimal",
        content_hash=HASH_A,
        created_at=UTC_NOW,
    )
    obs = OhlcvObservation(
        id=obs_id,
        dataset_id=ds_id,
        source_row_number=1,
        ts_utc=UTC_NOW,
        source_timestamp="2026-12-22T10:00:00Z",
        open=big_price,
        high=big_price,
        low=fine_price,
        close=Decimal("100.123456789012345678"),
        volume=None,
        volume_status=VolumeStatus.DECLARED_NULL,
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
        observations=(
            NormalizedObservationRecord(
                source_row_number=1,
                source_timestamp="2026-12-22T10:00:00Z",
                disposition="accepted",
                observation=obs,
            ),
        ),
        accepted_count=1,
        warning_count=0,
        quarantined_count=0,
        rejected_count=0,
        effective_bar_convention_status=BarConventionStatus.CONFIRMED,
    )
    svc.persist_validated_dataset(job_id=reg.job_id, dataset=ds, provenance=prov, report=report)

    retrieval = HistoricalRetrievalService(session_factory)
    series = retrieval.get_analytically_eligible_series(ds_id)
    assert series.analytical_eligible is True
    assert series.bars[0].open == big_price
    assert series.bars[0].low == fine_price
    assert series.bars[0].close == Decimal("100.123456789012345678")

    # Immutability check: UPDATE and DELETE must be rejected by trigger
    with pytest.raises(DBAPIError, match="ADR-018"), pg_engine.begin() as conn:
        conn.execute(
            text(f"UPDATE {QUANTLAB_SCHEMA}.datasets SET version_number = 2 WHERE id = :id"),
            {"id": ds_id},
        )
    with pytest.raises(DBAPIError, match="ADR-018"), pg_engine.begin() as conn:
        conn.execute(
            text(f"DELETE FROM {QUANTLAB_SCHEMA}.ohlcv_observations WHERE id = :id"),
            {"id": obs_id},
        )

    # NaN rejection via SQL CHECK
    with pytest.raises(IntegrityError), pg_engine.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.ohlcv_observations "
                "(id, dataset_id, source_row_number, source_timestamp, open, high, low, close, volume_status, disposition) "
                "VALUES (:id, :ds, 2, '2026-12-23', 'NaN'::numeric, 1, 1, 1, 'declared_null', 'rejected')"
            ),
            {"id": uuid4(), "ds": ds_id},
        )


def test_duplicate_source_rows_and_unconfirmed_daily_bars_persist(pg_engine, seed_refs) -> None:
    session_factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    svc = MarketDataPersistenceService(session_factory, clock=lambda: UTC_NOW)
    reg = svc.register_import_job(provider_id=seed_refs["prov_id"])
    ds_id, vr_id = uuid4(), uuid4()

    ds = Dataset(
        id=ds_id,
        version_number=1,
        instrument_id=seed_refs["inst_id"],
        provider_id=seed_refs["prov_id"],
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        frequency=Frequency.D1,
        adjustment_method=AdjustmentMethod.RAW,
        quote_currency="PKR",
        effective_source_timezone="Asia/Karachi",
        effective_calendar_id="PSX",
        effective_bar_label_convention=BarLabelConvention.UNCONFIRMED,
        effective_bar_convention_status=BarConventionStatus.UNCONFIRMED,
        content_hash=HASH_A,
        retrieved_at=UTC_NOW,
    )
    prov = ProvenanceRecord(
        id=uuid4(),
        dataset_id=ds_id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=seed_refs["prov_id"],
        source_reference="test:dupes",
        content_hash=HASH_A,
        created_at=UTC_NOW,
    )
    bar1 = OhlcvObservation(
        id=uuid4(),
        dataset_id=ds_id,
        source_row_number=1,
        ts_utc=None,
        session_date=date(2026, 12, 22),
        source_timestamp="2026-12-22",
        open=Decimal(10),
        high=Decimal(12),
        low=Decimal(9),
        close=Decimal(11),
        volume=Decimal(100),
        volume_status=VolumeStatus.PRESENT,
    )
    bar2 = bar1.model_copy(update={"id": uuid4()})  # duplicate row_number & session_date
    vr = ValidationResult(
        id=vr_id,
        dataset_id=ds_id,
        validator_version="1.0.0",
        outcome=ValidationOutcome.REJECTED,
        critical_count=1,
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
        total_issue_count=1,
        observations=(
            NormalizedObservationRecord(
                source_row_number=1,
                source_timestamp="2026-12-22",
                disposition="quarantined",
                observation=bar1,
            ),
            NormalizedObservationRecord(
                source_row_number=1,
                source_timestamp="2026-12-22",
                disposition="rejected",
                observation=bar2,
                issue_codes=("DUPLICATE_SOURCE_ROW_NUMBER",),
            ),
        ),
        accepted_count=0,
        warning_count=0,
        quarantined_count=1,
        rejected_count=1,
        effective_bar_convention_status=BarConventionStatus.UNCONFIRMED,
    )
    res = svc.persist_validated_dataset(job_id=reg.job_id, dataset=ds, provenance=prov, report=report)
    assert res.observations_persisted == 2

    retrieval = HistoricalRetrievalService(session_factory)
    assert len(retrieval.get_raw_observations(ds_id)) == 2
    series = retrieval.get_analytically_eligible_series(ds_id)
    assert series.analytical_eligible is False
    assert series.bars == ()


def test_tx2_rollback_records_tx3_failure_with_no_orphan_dataset(pg_engine, seed_refs) -> None:
    session_factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    svc = MarketDataPersistenceService(session_factory, clock=lambda: UTC_NOW)
    reg = svc.register_import_job(provider_id=seed_refs["prov_id"])
    ds_id = uuid4()
    bad_vr = ValidationResult(
        id=uuid4(),
        dataset_id=ds_id,
        validator_version="1.0.0",
        outcome=ValidationOutcome.VALID,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        checked_at=UTC_NOW,
    )
    ds = Dataset(
        id=ds_id,
        version_number=1,
        instrument_id=uuid4(),  # nonexistent FK forces Tx 2 rollback
        provider_id=seed_refs["prov_id"],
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
    prov = ProvenanceRecord(
        id=uuid4(),
        dataset_id=ds_id,
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        provider_id=seed_refs["prov_id"],
        source_reference="test:rollback",
        content_hash=HASH_A,
        created_at=UTC_NOW,
    )
    report = NormalizationAndValidationReport(
        dataset_id=ds_id,
        validation_result=bad_vr,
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
    with pytest.raises(PersistenceWorkflowError):
        svc.persist_validated_dataset(job_id=reg.job_id, dataset=ds, provenance=prov, report=report)

    with session_factory() as session:
        job = session.get(DataImportJobModel, reg.job_id)
        assert job is not None
        assert job.status == ImportJobStatus.FAILED.value
        assert job.dataset_id is None
        assert job.error_code == "PERSISTENCE_DB_ERROR"


@pytest.mark.skipif(
    not TEST_APP_DB_URL,
    reason="TEST_APP_DATABASE_URL not set; non-owner quantlab_app test skipped.",
)
def test_non_owner_app_role_cannot_disable_triggers_or_mutate_immutable() -> None:
    app_eng = create_engine(TEST_APP_DB_URL, future=True)
    try:
        # Verify runtime role sees the migrated schema (never pass vacuously on UndefinedTable)
        with app_eng.connect() as conn:
            count = conn.execute(
                text(f"SELECT count(*) FROM {QUANTLAB_SCHEMA}.exchanges")
            ).scalar_one()
            assert count >= 0
        # Runtime role cannot create schemas (database-level privilege)
        with pytest.raises(DBAPIError, match="permission denied"), app_eng.begin() as conn:
            conn.execute(text("CREATE SCHEMA unauthorized_app_schema"))
        # Runtime role cannot disable triggers
        with pytest.raises(DBAPIError, match="must be owner|permission denied"), app_eng.begin() as conn:
            conn.execute(
                text(
                    f"ALTER TABLE {QUANTLAB_SCHEMA}.datasets "
                    "DISABLE TRIGGER trg_datasets_immutable_row"
                )
            )
        with pytest.raises(DBAPIError, match="permission denied|ADR-018"), app_eng.begin() as conn:
            conn.execute(text(f"TRUNCATE TABLE {QUANTLAB_SCHEMA}.datasets"))
        # Runtime role cannot write to reference tables
        with pytest.raises(DBAPIError, match="permission denied"), app_eng.begin() as conn:
            conn.execute(
                text(
                    f"INSERT INTO {QUANTLAB_SCHEMA}.exchanges (id, code, name, timezone, calendar_id) "
                    "VALUES (:id, 'BAD', 'Bad', 'UTC', 'UTC')"
                ),
                {"id": uuid4()},
            )
        # Runtime role cannot UPDATE/DELETE ValidationResult or ValidationRunSummary
        for tbl in ("validation_results", "validation_run_summaries"):
            with pytest.raises(DBAPIError, match="permission denied|ADR-018"), app_eng.begin() as conn:
                conn.execute(text(f"DELETE FROM {QUANTLAB_SCHEMA}.{tbl}"))
    finally:
        app_eng.dispose()


def test_concurrent_expired_lease_claim_and_idempotency(pg_engine, seed_refs) -> None:
    from quantlab.api.db.repositories import ImportJobRepository

    session_factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    svc = MarketDataPersistenceService(session_factory, clock=lambda: UTC_NOW)

    # 1. Concurrent duplicate idempotency_key submission -> exactly one job created
    idem_key = f"idem-{uuid4()}"

    def _register(_: int):
        return svc.register_import_job(
            provider_id=seed_refs["prov_id"],
            idempotency_key=idem_key,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_register, (1, 2)))
    assert len({r.job_id for r in results}) == 1
    assert sum(1 for r in results if not r.already_existed) == 1

    # 2. Expired running lease: two concurrent workers cannot both claim it
    # Register with an earlier deterministic UTC clock so created_at <= started_at
    # <= claimed_at <= lease_expires_at < UTC_NOW satisfies all lifecycle CHECKs.
    job_created_at = UTC_NOW - timedelta(seconds=120)
    started_at = UTC_NOW - timedelta(seconds=70)
    expired = UTC_NOW - timedelta(seconds=10)
    early_svc = MarketDataPersistenceService(session_factory, clock=lambda: job_created_at)
    reg = early_svc.register_import_job(provider_id=seed_refs["prov_id"])
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"UPDATE {QUANTLAB_SCHEMA}.data_import_jobs "
                "SET status = 'running', started_at = :t, claimed_at = :t, "
                "lease_expires_at = :exp, retry_count = 1 WHERE id = :id"
            ),
            {"t": started_at, "exp": expired, "id": reg.job_id},
        )

    def _claim(_: int) -> bool:
        with session_factory() as s, s.begin():
            return ImportJobRepository(s).try_claim(
                reg.job_id, now_utc=UTC_NOW, lease_seconds=300
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(_claim, (1, 2)))
    assert claims.count(True) == 1
    assert claims.count(False) == 1

    # 3. Stale job reaching max_retries transitions to terminal failed.
    # Evaluate recovery after the winning 300s lease has genuinely expired so
    # created_at <= started_at <= claimed_at <= lease_expires_at < recovery_now.
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"UPDATE {QUANTLAB_SCHEMA}.data_import_jobs "
                "SET retry_count = 3 WHERE id = :id"
            ),
            {"id": reg.job_id},
        )
    recovery_now = UTC_NOW + timedelta(seconds=305)
    recovery_svc = MarketDataPersistenceService(session_factory, clock=lambda: recovery_now)
    recovery = recovery_svc.recover_stale_import_jobs(max_retries=3)
    assert recovery.failed_exceeded_retries >= 1
    with session_factory() as s:
        job = s.get(DataImportJobModel, reg.job_id)
        assert job is not None
        assert job.status == ImportJobStatus.FAILED.value
        assert job.error_code == "LEASE_EXPIRED_MAX_RETRIES"


def test_write_once_dataset_id_and_partial_unique_eligible_daily(pg_engine, seed_refs) -> None:
    session_factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    svc = MarketDataPersistenceService(session_factory, clock=lambda: UTC_NOW)
    reg = svc.register_import_job(provider_id=seed_refs["prov_id"])
    ds_id = uuid4()
    other_ds_id = uuid4()

    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.datasets "
                "(id, version_number, instrument_id, provider_id, data_origin, temporal_class, "
                "is_synthetic, frequency, adjustment_method, quote_currency, "
                "effective_source_timezone, effective_calendar_id, "
                "effective_bar_label_convention, effective_bar_convention_status, "
                "content_hash, retrieved_at) "
                "VALUES (:id, 1, :inst, :prov, 'user_csv', 'historical', false, '1d', 'raw', "
                "'PKR', 'Asia/Karachi', 'PSX', 'open', 'confirmed', :h, :ts)"
            ),
            {
                "id": ds_id,
                "inst": seed_refs["inst_id"],
                "prov": seed_refs["prov_id"],
                "h": HASH_A,
                "ts": UTC_NOW,
            },
        )

    # First NULL -> valid dataset_id succeeds
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"UPDATE {QUANTLAB_SCHEMA}.data_import_jobs "
                "SET status = 'running', dataset_id = :ds WHERE id = :id"
            ),
            {"ds": ds_id, "id": reg.job_id},
        )
    # Reassignment to another UUID or clearing back to NULL fails
    with pytest.raises(DBAPIError, match="write-once"), pg_engine.begin() as conn:
        conn.execute(
            text(
                f"UPDATE {QUANTLAB_SCHEMA}.data_import_jobs "
                "SET dataset_id = :other WHERE id = :id"
            ),
            {"other": other_ds_id, "id": reg.job_id},
        )
    with pytest.raises(DBAPIError, match="write-once"), pg_engine.begin() as conn:
        conn.execute(
            text(
                f"UPDATE {QUANTLAB_SCHEMA}.data_import_jobs "
                "SET dataset_id = NULL WHERE id = :id"
            ),
            {"id": reg.job_id},
        )

    # Duplicate ELIGIBLE daily bar with ts_utc IS NULL rejected by partial unique index
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.ohlcv_observations "
                "(id, dataset_id, source_row_number, ts_utc, session_date, source_timestamp, "
                "open, high, low, close, volume_status, disposition) "
                "VALUES (:id, :ds, 1, NULL, '2026-12-22', '2026-12-22', 10, 12, 9, 11, 'declared_null', 'accepted')"
            ),
            {"id": uuid4(), "ds": ds_id},
        )
    with pytest.raises(IntegrityError), pg_engine.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.ohlcv_observations "
                "(id, dataset_id, source_row_number, ts_utc, session_date, source_timestamp, "
                "open, high, low, close, volume_status, disposition) "
                "VALUES (:id, :ds, 2, NULL, '2026-12-22', '2026-12-22', 10, 12, 9, 11, 'declared_null', 'accepted')"
            ),
            {"id": uuid4(), "ds": ds_id},
        )
