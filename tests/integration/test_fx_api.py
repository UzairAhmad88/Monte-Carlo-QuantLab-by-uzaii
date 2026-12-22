"""Tier 2 FastAPI integration tests for Step 2.8 FX CSV routes."""

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient

from quantlab.api.db.repositories.import_job_repo import ImportJobRepository
from quantlab.api.main import app
from quantlab.api.routes.fx import get_fx_service
from quantlab.api.services.fx_api import FxApiService, FxCsvColumnMapping, FxRatePageDTO
from quantlab.api.services.market_data_api_schemas import ImportDatasetResponse
from quantlab.api.services.market_data_persistence import ImportRegistrationResult
from quantlab.market_data.providers.csv_provider import DEFAULT_MAX_FILE_BYTES
from quantlab.schemas import DataOrigin, ImportJobStatus, TemporalClass, ValidationOutcome


def test_fx_routes_openapi_upload_and_rates() -> None:
    ds_id = uuid4()
    job_id = uuid4()
    inst_id = uuid4()
    fake_svc = MagicMock(spec=FxApiService)
    fake_svc.import_fx_csv_bytes.return_value = ImportDatasetResponse(
        job_id=job_id,
        already_existed=False,
        job_status=ImportJobStatus.COMPLETED,
        dataset_id=ds_id,
        instrument_symbol="FX",
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        validation_outcome=ValidationOutcome.VALID,
        observations_persisted=1,
        accepted_count=1,
        analytical_eligible=True,
    )
    fake_svc.get_fx_rates.return_value = FxRatePageDTO(
        dataset_id=ds_id,
        mode="eligible",
        order_by="ts_utc",
        direction="asc",
        analytical_eligible=True,
        items=[],
        next_cursor=None,
        limit=1000,
    )

    app.dependency_overrides[get_fx_service] = lambda: fake_svc
    try:
        client = TestClient(app)
        paths = client.get("/openapi.json").json()["paths"]
        assert "/api/v1/fx/upload" in paths
        assert "/api/v1/fx/rates" in paths

        up = client.post(
            "/api/v1/fx/upload",
            headers={"Idempotency-Key": "fx-req-1"},
            files={
                "file": (
                    "usdpkr.csv",
                    b"base_currency,quote_currency,rate,timestamp\nUSD,PKR,280.00,2026-12-22T10:00:00Z\n",
                    "text/csv",
                )
            },
            data={
                "instrument_id": str(inst_id),
                "temporal_class": "historical",
                "base_currency_col": "base_currency",
                "quote_currency_col": "quote_currency",
                "rate_col": "rate",
                "timestamp_col": "timestamp",
                "attestation_scope": "internal_research_only",
                "attestation_actor": "owner",
            },
        )
        assert up.status_code == 201
        assert fake_svc.import_fx_csv_bytes.call_args.kwargs["idempotency_key"] == "fx-req-1"

        rates = client.get(f"/api/v1/fx/rates?dataset_id={ds_id}&base_currency=USD&quote_currency=PKR")
        assert rates.status_code == 200
        assert rates.json()["mode"] == "eligible"

        big = client.post(
            "/api/v1/fx/upload",
            files={"file": ("big.csv", b"x" * (DEFAULT_MAX_FILE_BYTES + 1), "text/csv")},
            data={
                "instrument_id": str(inst_id),
                "temporal_class": "historical",
                "base_currency_col": "base_currency",
                "quote_currency_col": "quote_currency",
                "rate_col": "rate",
                "timestamp_col": "timestamp",
                "attestation_scope": "internal_research_only",
                "attestation_actor": "owner",
            },
        )
        assert big.status_code == 413
    finally:
        app.dependency_overrides.clear()


def test_fx_import_uses_fresh_monotonic_lifecycle_timestamps() -> None:
    """Ensure started_at and completed_at never regress before created_at."""
    ingest_time = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)
    created_time = ingest_time + timedelta(seconds=5)
    claim_time = ingest_time + timedelta(seconds=6)
    jittered_complete_time = ingest_time + timedelta(seconds=4)  # behind claim_time

    clock_ticks = iter([claim_time, jittered_complete_time])
    job_id = uuid4()
    prov_id = uuid4()
    inst_id = uuid4()

    fake_session = MagicMock()
    fake_session_ctx = MagicMock()
    fake_session_ctx.__enter__.return_value = fake_session
    fake_session_ctx.__exit__.return_value = False
    fake_tx_ctx = MagicMock()
    fake_tx_ctx.__enter__.return_value = fake_tx_ctx
    fake_tx_ctx.__exit__.return_value = False
    fake_session.begin.return_value = fake_tx_ctx
    fake_sf = MagicMock(return_value=fake_session_ctx)

    svc = FxApiService(fake_sf)
    svc._resolve_provider_id = MagicMock(return_value=prov_id)  # type: ignore[method-assign]
    svc._persistence = MagicMock()
    svc._persistence._clock.side_effect = lambda: next(clock_ticks)
    svc._persistence.register_import_job.return_value = ImportRegistrationResult(
        job_id=job_id,
        already_existed=False,
        status=ImportJobStatus.PENDING,
        dataset_id=None,
    )

    captured: dict[str, datetime] = {}

    def _capture_claim(self_repo, _job_id, *, now_utc, lease_seconds=300):
        captured["started_at"] = now_utc
        return True

    def _capture_finalize(self_repo, _job_id, *, completed_at, **_kwargs):
        captured["completed_at"] = completed_at
        return True

    with (
        patch("quantlab.api.services.fx_api.datetime") as mock_dt,
        patch.object(ImportJobRepository, "try_claim", _capture_claim),
        patch.object(ImportJobRepository, "finalize_with_dataset", _capture_finalize),
        patch("quantlab.api.services.fx_api.DatasetRepository"),
        patch("quantlab.api.services.fx_api.FxRepository") as mock_fx_repo,
        patch("quantlab.api.services.fx_api.ValidationRepository"),
    ):
        mock_dt.now.return_value = ingest_time
        mock_fx_repo.return_value.get_pair.return_value = None
        mock_fx_repo.return_value.bulk_insert_rates.return_value = 1

        resp = svc.import_fx_csv_bytes(
            raw_bytes=(
                b"base_currency,quote_currency,rate,timestamp\n"
                b"USD,PKR,280.50,2026-12-22T10:00:00Z\n"
            ),
            file_name="usdpkr.csv",
            instrument_id=inst_id,
            temporal_class=TemporalClass.HISTORICAL,
            column_mapping=FxCsvColumnMapping(
                base_currency="base_currency",
                quote_currency="quote_currency",
                rate="rate",
                timestamp="timestamp",
            ),
            attestation_scope="internal_research_only",
            attestation_actor="tester",
        )

    assert resp.job_id == job_id
    assert captured["started_at"] == claim_time
    assert captured["started_at"] >= created_time
    assert captured["completed_at"] >= captured["started_at"]
    assert captured["completed_at"] >= created_time
