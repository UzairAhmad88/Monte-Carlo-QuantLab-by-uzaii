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

    ex_id, mkt_id, inst_id = uuid4(), uuid4(), uuid4()
    with eng.begin() as conn:
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.exchanges (id, code, name, timezone, calendar_id) "
                "VALUES (:id, :code, 'Pakistan Stock Exchange', 'Asia/Karachi', 'PSX')"
            ),
            {"id": ex_id, "code": f"PSX_FX_{ex_id.hex[:6]}"},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.markets (id, code, exchange_id, trading_convention) "
                "VALUES (:id, :code, :ex_id, 'T+2')"
            ),
            {"id": mkt_id, "code": f"MKT_FX_{mkt_id.hex[:6]}", "ex_id": ex_id},
        )
        conn.execute(
            text(
                f"INSERT INTO {QUANTLAB_SCHEMA}.instruments "
                "(id, symbol, name, asset_class, market_id, quote_currency, availability) "
                "VALUES (:id, 'PSO', 'Pakistan State Oil', 'equity', :mkt, 'PKR', 'enabled')"
            ),
            {"id": inst_id, "mkt": mkt_id},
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
        yield TestClient(app), inst_id, eng
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_fx_csv_upload_retrieve_direction_and_null_daily_pagination(pg_fx_client) -> None:
    client, inst_id, eng = pg_fx_client

    # 1. Timestamped confirmed FX CSV: exact Decimal, direction, provenance, cursor pagination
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
    up_body = up.json()
    ds_id = up_body["dataset_id"]
    assert up_body["analytical_eligible"] is True
    assert up_body["observations_persisted"] == 2

    # Verify dataset association and provenance record persisted in PostgreSQL
    with eng.connect() as conn:
        ds_row = conn.execute(
            text(
                f"SELECT instrument_id, data_origin, temporal_class "
                f"FROM {QUANTLAB_SCHEMA}.datasets WHERE id = :ds_id"
            ),
            {"ds_id": ds_id},
        ).one()
        assert str(ds_row.instrument_id) == str(inst_id)
        assert ds_row.data_origin == "user_csv"
        assert ds_row.temporal_class == "historical"

        prov_row = conn.execute(
            text(
                f"SELECT dataset_id, rights_attestation_scope, rights_attestation_actor "
                f"FROM {QUANTLAB_SCHEMA}.provenance_records WHERE dataset_id = :ds_id"
            ),
            {"ds_id": ds_id},
        ).one()
        assert str(prov_row.dataset_id) == ds_id
        assert prov_row.rights_attestation_scope == "internal_research_only"
        assert prov_row.rights_attestation_actor == "ci-owner"

    p1 = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=USD&quote_currency=PKR&limit=1"
    )
    assert p1.status_code == 200
    p1_item = p1.json()["items"][0]
    assert p1_item["rate"] == "280.123456789012345678"
    assert p1_item["base_currency"] == "USD"
    assert p1_item["quote_currency"] == "PKR"
    assert p1_item["is_inverted"] is False
    cursor = p1.json()["next_cursor"]
    assert cursor is not None
    p2 = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=USD&quote_currency=PKR&limit=1&cursor={cursor}"
    )
    assert p2.status_code == 200
    assert len(p2.json()["items"]) == 1
    assert p2.json()["items"][0]["rate"] == "280.500000000000000000" or p2.json()["items"][0]["rate"] == "280.50"
    assert p2.json()["next_cursor"] is None
    # Inverse direction returns empty (no silent inversion!)
    inv = client.get(
        f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=PKR&quote_currency=USD"
    )
    assert inv.status_code == 200
    assert inv.json()["items"] == []

    # 2. Daily date-only FX CSV with unresolved timestamps (ts_utc IS NULL)
    # Includes two rows sharing session_date 2026-12-20 to exercise deterministic
    # source_row_number tie-breaking and partial eligible unique indexing.
    daily_csv_bytes = (
        b"base_currency,quote_currency,rate,timestamp\n"
        b"USD,PKR,281.00,2026-12-20\n"
        b"USD,PKR,281.00,2026-12-20\n"
        b"USD,PKR,282.25,2026-12-21\n"
    )
    up_daily = client.post(
        "/api/v1/fx/upload",
        headers={"Idempotency-Key": f"fx-e2e-daily-{uuid4()}"},
        files={"file": ("usdpkr_daily.csv", daily_csv_bytes, "text/csv")},
        data={
            "instrument_id": str(inst_id),
            "temporal_class": "historical",
            "base_currency_col": "base_currency",
            "quote_currency_col": "quote_currency",
            "rate_col": "rate",
            "timestamp_col": "timestamp",
            "frequency": "1d",
            "source_timezone": "Asia/Karachi",
            "calendar_id": "FX",
            "bar_label_convention": "unconfirmed",
            "bar_convention_status": "unconfirmed",
            "attestation_scope": "internal_research_only",
            "attestation_actor": "ci-owner",
        },
    )
    assert up_daily.status_code == 201, up_daily.text
    daily_body = up_daily.json()
    daily_ds_id = daily_body["dataset_id"]
    assert daily_body["analytical_eligible"] is False
    assert daily_body["observations_persisted"] == 3

    # Verify raw PostgreSQL rows keep ts_utc IS NULL (never fabricated midnight)
    # and exact issue_codes: UNCONFIRMED_DAILY_CONVENTION (HIGH) quarantines all 3 rows,
    # while DUPLICATE_FX_SESSION_DATE (HIGH) is flagged ONLY on subsequent duplicate row 2.
    with eng.connect() as conn:
        raw_rows = conn.execute(
            text(
                f"SELECT source_row_number, ts_utc, session_date, disposition, issue_codes "
                f"FROM {QUANTLAB_SCHEMA}.fx_rates "
                f"WHERE dataset_id = :ds_id ORDER BY source_row_number ASC"
            ),
            {"ds_id": daily_ds_id},
        ).all()
        assert len(raw_rows) == 3
        assert all(row.ts_utc is None for row in raw_rows)
        assert [row.session_date.isoformat() for row in raw_rows] == [
            "2026-12-20",
            "2026-12-20",
            "2026-12-21",
        ]
        assert [row.disposition for row in raw_rows] == [
            "quarantined",
            "quarantined",
            "quarantined",
        ]
        assert list(raw_rows[0].issue_codes) == ["UNCONFIRMED_DAILY_CONVENTION"]
        assert list(raw_rows[1].issue_codes) == [
            "UNCONFIRMED_DAILY_CONVENTION",
            "DUPLICATE_FX_SESSION_DATE",
        ]
        assert list(raw_rows[2].issue_codes) == ["UNCONFIRMED_DAILY_CONVENTION"]

    # Unconfirmed daily bars return empty in eligible mode
    elig_daily = client.get(f"/api/v1/fx/rates?dataset_id={daily_ds_id}&mode=eligible")
    assert elig_daily.status_code == 200
    assert elig_daily.json()["analytical_eligible"] is False
    assert elig_daily.json()["items"] == []

    # Ordering by ts_utc is rejected when NULL ts_utc exists
    bad_order = client.get(
        f"/api/v1/fx/rates?dataset_id={daily_ds_id}&mode=raw&order_by=ts_utc"
    )
    assert bad_order.status_code == 422

    # Cursor pagination by session_date with deterministic source_row_number tie-break
    dp1 = client.get(
        f"/api/v1/fx/rates?dataset_id={daily_ds_id}&base_currency=USD&quote_currency=PKR"
        "&mode=raw&order_by=session_date&direction=asc&limit=1"
    )
    assert dp1.status_code == 200
    dp1_item = dp1.json()["items"][0]
    assert dp1_item["ts_utc"] is None
    assert dp1_item["session_date"] == "2026-12-20"
    assert dp1_item["source_row_number"] == 1
    assert dp1_item["disposition"] == "quarantined"
    assert dp1_item["issue_codes"] == ["UNCONFIRMED_DAILY_CONVENTION"]
    dc1 = dp1.json()["next_cursor"]
    assert dc1 is not None

    dp2 = client.get(
        f"/api/v1/fx/rates?dataset_id={daily_ds_id}&base_currency=USD&quote_currency=PKR"
        f"&mode=raw&order_by=session_date&direction=asc&limit=1&cursor={dc1}"
    )
    assert dp2.status_code == 200
    dp2_item = dp2.json()["items"][0]
    assert dp2_item["ts_utc"] is None
    assert dp2_item["session_date"] == "2026-12-20"
    assert dp2_item["source_row_number"] == 2
    assert dp2_item["disposition"] == "quarantined"
    assert dp2_item["issue_codes"] == [
        "UNCONFIRMED_DAILY_CONVENTION",
        "DUPLICATE_FX_SESSION_DATE",
    ]
    dc2 = dp2.json()["next_cursor"]
    assert dc2 is not None

    dp3 = client.get(
        f"/api/v1/fx/rates?dataset_id={daily_ds_id}&base_currency=USD&quote_currency=PKR"
        f"&mode=raw&order_by=session_date&direction=asc&limit=1&cursor={dc2}"
    )
    assert dp3.status_code == 200
    dp3_item = dp3.json()["items"][0]
    assert dp3_item["ts_utc"] is None
    assert dp3_item["session_date"] == "2026-12-21"
    assert dp3_item["source_row_number"] == 3
    assert dp3_item["disposition"] == "quarantined"
    assert dp3_item["issue_codes"] == ["UNCONFIRMED_DAILY_CONVENTION"]
    assert dp3.json()["next_cursor"] is None

    # Inverse direction returns empty for daily dataset too
    inv_daily = client.get(
        f"/api/v1/fx/rates?dataset_id={daily_ds_id}&base_currency=PKR&quote_currency=USD&mode=raw"
    )
    assert inv_daily.status_code == 200
    assert inv_daily.json()["items"] == []
