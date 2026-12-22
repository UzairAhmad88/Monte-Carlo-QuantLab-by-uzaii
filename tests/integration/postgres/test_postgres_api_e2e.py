"""Tier 3 PostgreSQL 16 end-to-end API integration test for Step 2.7."""

import os
import re
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from alembic import command
from quantlab.api.db.base import QUANTLAB_SCHEMA
from quantlab.api.main import app
from quantlab.api.routes.market_data import get_market_data_service
from quantlab.api.services.instrument_registry import get_instrument
from quantlab.api.services.market_data_api import MarketDataApiService

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not TEST_DB_URL,
    reason="TEST_DATABASE_URL not set; real PostgreSQL 16 required for API E2E test.",
)


@pytest.fixture(scope="module")
def pg_api_client():
    cfg = Config("alembic.ini")
    os.environ["MIGRATION_DATABASE_URL"] = TEST_DB_URL
    command.upgrade(cfg, "head")
    eng = create_engine(TEST_DB_URL, pool_pre_ping=True, future=True)
    set_role = os.getenv("MIGRATION_SET_ROLE", "").strip()
    if set_role:
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", set_role):
            raise ValueError(f"Invalid MIGRATION_SET_ROLE identifier: {set_role!r}")

        @event.listens_for(eng, "connect")
        def _set_role(dbapi_conn, _conn_record) -> None:
            with dbapi_conn.cursor() as cur:
                cur.execute(f"SET ROLE {set_role}")
            dbapi_conn.commit()

    # Seed authoritative reference rows needed by API routes (idempotent).
    pso = get_instrument("PSO")
    btc = get_instrument("BTCUSDT")
    assert pso is not None and btc is not None

    with eng.begin() as conn:
        psx_id = uuid4()
        mkt_id = uuid4()
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.exchanges (id, code, name, timezone, calendar_id) "
                "VALUES (:id, 'PSX', 'Pakistan Stock Exchange', 'Asia/Karachi', 'PSX') "
                "ON CONFLICT (code) DO NOTHING"
            ),
            {"id": psx_id},
        )
        ex_row_id = conn.execute(
            text(f"SELECT id FROM {QUANTLAB_SCHEMA}.exchanges WHERE code = 'PSX'")
        ).scalar_one()
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.markets (id, code, exchange_id, trading_convention) "
                "VALUES (:id, 'PSX_E2E', :ex_id, 'T+2') ON CONFLICT (code) DO NOTHING"
            ),
            {"id": mkt_id, "ex_id": ex_row_id},
        )
        mkt_row_id = conn.execute(
            text(f"SELECT id FROM {QUANTLAB_SCHEMA}.markets WHERE code = 'PSX_E2E'")
        ).scalar_one()
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.instruments "
                "(id, symbol, name, asset_class, market_id, quote_currency, availability) "
                "VALUES (:id, 'PSO', 'Pakistan State Oil', 'equity', :mkt, 'PKR', 'enabled') "
                "ON CONFLICT (symbol, market_id) DO NOTHING"
            ),
            {"id": pso.id, "mkt": mkt_row_id},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.instruments "
                "(id, symbol, name, asset_class, market_id, quote_currency, availability) "
                "VALUES (:id, 'BTCUSDT', 'Bitcoin / Tether', 'crypto', :mkt, 'USDT', 'enabled') "
                "ON CONFLICT (symbol, market_id) DO NOTHING"
            ),
            {"id": btc.id, "mkt": mkt_row_id},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.data_providers "
                "(id, code, name, default_origin, licence_status, requires_auth) "
                "VALUES (:id, 'user_csv', 'User CSV Upload', 'user_csv', 'cleared', false) "
                "ON CONFLICT (code) DO NOTHING"
            ),
            {"id": uuid4()},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.data_providers "
                "(id, code, name, default_origin, licence_status, requires_auth) "
                "VALUES (:id, 'synthetic_gbm', 'Synthetic GBM', 'synthetic', 'not_required', false) "
                "ON CONFLICT (code) DO NOTHING"
            ),
            {"id": uuid4()},
        )

    sf = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    app.dependency_overrides[get_market_data_service] = lambda: MarketDataApiService(sf)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_full_api_e2e_multipart_synthetic_null_daily_and_cursor(pg_api_client) -> None:
    client = pg_api_client

    # 1. Multipart CSV upload (confirmed UTC timestamps)
    csv_bytes = (
        b"Date,Open,High,Low,Close,Volume\n"
        b"2026-12-20T10:00:00Z,100.00,105.00,99.00,102.00,500\n"
        b"2026-12-21T10:00:00Z,102.00,106.00,101.00,104.00,600\n"
        b"2026-12-22T10:00:00Z,104.00,107.00,103.00,105.00,700\n"
    )
    up = client.post(
        "/api/v1/datasets/csv/upload",
        headers={"Idempotency-Key": f"e2e-csv-{uuid4()}"},
        files={"file": ("pso.csv", csv_bytes, "text/csv")},
        data={
            "instrument": "PSO",
            "temporal_class": "historical",
            "timestamp_col": "Date",
            "open_col": "Open",
            "high_col": "High",
            "low_col": "Low",
            "close_col": "Close",
            "volume_col": "Volume",
            "bar_label_convention": "open",
            "bar_convention_status": "confirmed",
            "source_timezone": "UTC",
            "attestation_scope": "internal_research_only",
            "attestation_actor": "ci-owner",
        },
    )
    assert up.status_code == 201, up.text
    csv_ds_id = up.json()["dataset_id"]
    csv_job_id = up.json()["job_id"]
    assert up.json()["analytical_eligible"] is True

    # 2. Import job, dataset detail, quality report, validation history
    assert client.get(f"/api/v1/import-jobs/{csv_job_id}").status_code == 200
    assert client.get("/api/v1/import-jobs").status_code == 200
    detail = client.get(f"/api/v1/datasets/{csv_ds_id}")
    assert detail.status_code == 200
    assert detail.json()["provenance"]["rights_attestation_scope"] == "internal_research_only"
    assert client.get(f"/api/v1/datasets/{csv_ds_id}/quality-report").status_code == 200
    assert len(client.get(f"/api/v1/datasets/{csv_ds_id}/validation-history").json()) == 1

    # 3. Instrument-scoped retrieval with cursor pagination across pages
    p1 = client.get("/api/v1/instruments/PSO/observations?frequency=1d&limit=2")
    assert p1.status_code == 200
    assert len(p1.json()["items"]) == 2
    cursor = p1.json()["next_cursor"]
    assert cursor is not None
    p2 = client.get(f"/api/v1/instruments/PSO/observations?frequency=1d&limit=2&cursor={cursor}")
    assert p2.status_code == 200
    assert len(p2.json()["items"]) == 1
    assert p2.json()["next_cursor"] is None

    # 4. Synthetic dataset generation
    synth = client.post(
        "/api/v1/datasets/synthetic",
        json={
            "instrument": "BTCUSDT",
            "starting_price": 50000.0,
            "mu_annual": 0.05,
            "sigma_annual": 0.4,
            "periods_per_year": 365.0,
            "n_bars": 3,
            "frequency": "1d",
            "seed": 99,
            "start_ts_utc": "2026-12-20T00:00:00Z",
        },
    )
    assert synth.status_code == 201, synth.text
    assert synth.json()["is_synthetic"] is True

    # 5. Unconfirmed daily date-only bars (ts_utc IS NULL) -> session_date pagination
    daily_csv = (
        b"Date,Open,High,Low,Close,Volume\n"
        b"2026-12-20,10.00,11.00,9.50,10.50,100\n"
        b"2026-12-21,10.50,11.50,10.00,11.00,200\n"
    )
    up_daily = client.post(
        "/api/v1/datasets/csv/upload",
        headers={"Idempotency-Key": f"e2e-daily-{uuid4()}"},
        files={"file": ("pso_daily.csv", daily_csv, "text/csv")},
        data={
            "instrument": "PSO",
            "temporal_class": "historical",
            "timestamp_col": "Date",
            "open_col": "Open",
            "high_col": "High",
            "low_col": "Low",
            "close_col": "Close",
            "volume_col": "Volume",
            "bar_label_convention": "unconfirmed",
            "bar_convention_status": "unconfirmed",
            "source_timezone": "Asia/Karachi",
            "attestation_scope": "internal_research_only",
            "attestation_actor": "ci-owner",
        },
    )
    assert up_daily.status_code == 201, up_daily.text
    daily_ds_id = up_daily.json()["dataset_id"]
    # Eligible mode returns empty because bar convention is unconfirmed
    elig_daily = client.get(f"/api/v1/datasets/{daily_ds_id}/observations?mode=eligible")
    assert elig_daily.status_code == 200
    assert elig_daily.json()["analytical_eligible"] is False
    assert elig_daily.json()["items"] == []
    # Raw mode with order_by=ts_utc is rejected (422), while session_date paginates cleanly
    bad_order = client.get(
        f"/api/v1/datasets/{daily_ds_id}/observations?mode=raw&order_by=ts_utc"
    )
    assert bad_order.status_code == 422
    dp1 = client.get(
        f"/api/v1/datasets/{daily_ds_id}/observations?mode=raw&order_by=session_date&limit=1"
    )
    assert dp1.status_code == 200
    assert dp1.json()["items"][0]["ts_utc"] is None
    assert dp1.json()["items"][0]["session_date"] == "2026-12-20"
    dc = dp1.json()["next_cursor"]
    assert dc is not None
    dp2 = client.get(
        f"/api/v1/datasets/{daily_ds_id}/observations?mode=raw&order_by=session_date&limit=1&cursor={dc}"
    )
    assert dp2.status_code == 200
    assert dp2.json()["items"][0]["session_date"] == "2026-12-21"
