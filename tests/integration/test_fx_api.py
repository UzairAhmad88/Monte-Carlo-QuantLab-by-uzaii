"""Tier 2 FastAPI integration tests for Step 2.8 FX CSV routes."""

from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from quantlab.api.main import app
from quantlab.api.routes.fx import get_fx_service
from quantlab.api.services.fx_api import FxApiService, FxRatePageDTO
from quantlab.api.services.market_data_api_schemas import ImportDatasetResponse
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
