"""Tier 3 PostgreSQL 16 end-to-end FX CSV API integration test (Step 2.8)."""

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
from quantlab.api.routes.fx import get_fx_service
from quantlab.api.services.fx_api import FxApiService
from quantlab.api.services.instrument_registry import get_instrument

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not TEST_DB_URL,
    reason="TEST_DATABASE_URL not set; real PostgreSQL 16 required for FX E2E test.",
)


@pytest.fixture(scope="module")
def pg_fx_client():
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

    pso = get_instrument("PSO")
    assert pso is not None
    with eng.begin() as conn:
        ex_id, mkt_id = uuid4(), uuid4()
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.exchanges (id, code, name, timezone, calendar_id) "
                "VALUES (:id, 'PSX', 'Pakistan Stock Exchange', 'Asia/Karachi', 'PSX') "
                "ON CONFLICT (code) DO NOTHING"
            ),
            {"id": ex_id},
        )
        ex_row_id = conn.execute(
            text(f"SELECT id FROM {QUANTLAB_SCHEMA}.exchanges WHERE code = 'PSX'")
        ).scalar_one()
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.markets (id, code, exchange_id, trading_convention) "
                "VALUES (:id, 'PSX_FX_E2E', :ex_id, 'T+2') ON CONFLICT (code) DO NOTHING"
            ),
            {"id": mkt_id, "ex_id": ex_row_id},
        )
        mkt_row_id = conn.execute(
            text(f"SELECT id FROM {QUANTLAB_SCHEMA}.markets WHERE code = 'PSX_FX_E2E'")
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
                f"INSERT INTO {QUANTLAB_SCHEMA}.data_providers "
                "(id, code, name, default_origin, licence_status, requires_auth) "
                "VALUES (:id, 'user_csv', 'User CSV Upload', 'user_csv', 'cleared', false) "
                "ON CONFLICT (code) DO NOTHING"
            ),
            {"id": uuid4()},
        )

    sf = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    app.dependency_overrides[get_fx_service] = lambda: FxApiService(sf)
    try:
        yield TestClient(app), pso.id
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_fx_csv_upload_retrieve_and_null_daily_pagination(pg_fx_client) -> None:
    client, inst_id = pg_fx_client
    csv_bytes = (
        b"base_currency,quote_currency,rate,timestamp\n"
        b"USD,PKR,280.123456789012345678,2026-12-21T10:00:00Z\n"
        b"USD,PKR,280.50,2026-12-22T10:00:00Z\n"
    )
    up = client.post(
        "/api/v1/fx/upload",
        headers={"Idempotency-Key": f"fx-e2e-{uuid4()}"},
        files={"file": ("usdpkr.csv", csv_bytes, "text/csv")},
        data={
            "instrument_id": str(inst_id),
            "temporal_class": "historical",
            "base_currency_col": "base_currency",
            "quote_currency_col": "quote_currency",
            "rate_col": "rate",
            "timestamp_col": "timestamp",
            "bar_label_convention": "open",
            "bar_convention_status": "confirmed",
            "source_timezone": "UTC",
            "attestation_scope": "internal_research_only",
            "attestation_actor": "ci-owner",
        },
    )
    assert up.status_code == 201, up.text
    ds_id = up.json()["dataset_id"]
    assert up.json()["analytical_eligible"] is True

    p1 = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=USD&quote_currency=PKR&limit=1"
    )
    assert p1.status_code == 200
    assert p1.json()["items"][0]["rate"] == "280.123456789012345678"
    cursor = p1.json()["next_cursor"]
    assert cursor is not None
    p2 = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=USD&quote_currency=PKR&limit=1&cursor={cursor}"
    )
    assert p2.status_code == 200
    assert len(p2.json()["items"]) == 1
    # Inverse direction returns empty (no silent inversion!)
    inv = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=PKR&quote_currency=USD"
    )
    assert inv.status_code == 200
    assert inv.json()["items"] == []
