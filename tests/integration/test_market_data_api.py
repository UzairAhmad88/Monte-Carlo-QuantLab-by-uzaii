"""Phase 2 Step 2.7 API, instrument registry, and cursor pagination tests."""

from datetime import UTC, date, datetime
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from quantlab.api.db import session as db_session
from quantlab.api.main import app
from quantlab.api.routes.market_data import get_market_data_service
from quantlab.api.services.cursor import (
    CursorValidationError,
    compute_filter_hash,
    decode_cursor,
    encode_cursor,
)
from quantlab.api.services.market_data_api import ApiServiceError, MarketDataApiService
from quantlab.api.services.market_data_api_schemas import (
    CsvColumnMappingPayload,
    CsvImportRequest,
    CsvRightsAttestationPayload,
    DatasetDetailDTO,
    DatasetPageDTO,
    ImportDatasetResponse,
    ImportJobDTO,
    ImportJobPageDTO,
    ObservationPageDTO,
    QualityReportDTO,
    SyntheticDatasetApiRequest,
    ValidationHistoryItemDTO,
)
from quantlab.market_data.providers.csv_provider import DEFAULT_MAX_FILE_BYTES
from quantlab.market_data.providers.synthetic_provider import SYNTHETIC_NOTICE
from quantlab.schemas import (
    AdjustmentMethod,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    ImportJobStatus,
    TemporalClass,
    ValidationOutcome,
)

UTC_NOW = datetime(2026, 12, 22, 10, 0, 0, tzinfo=UTC)


# ---------------------------------------------------------------------------
# 1. Authoritative ADR-006 Instrument Registry API
# ---------------------------------------------------------------------------


def test_instrument_registry_matches_adr_006_exactly() -> None:
    db_session.dispose_engine()
    client = TestClient(app)
    resp = client.get("/api/v1/instruments")
    assert resp.status_code == 200
    items = resp.json()
    symbols = [item["symbol"] for item in items]
    assert symbols == ["PSO", "HBL", "OGDC", "MEBL", "XAUUSD", "BTCUSDT", "ETHUSDT"]
    assert "AAPL" not in symbols
    assert "EURUSD" not in symbols

    by_symbol = {item["symbol"]: item for item in items}
    assert by_symbol["BTCUSDT"]["quote_currency"] == "USDT"
    assert by_symbol["ETHUSDT"]["quote_currency"] == "USDT"
    assert by_symbol["XAUUSD"]["quote_currency"] == "USD"
    assert by_symbol["XAUUSD"]["market"] == "OTC"
    xau_note = (by_symbol["XAUUSD"]["note"] or "").lower()
    assert "lbma" in xau_note and "not be represented" in xau_note
    assert by_symbol["PSO"]["quote_currency"] == "PKR"
    assert db_session._engine is None


def test_instrument_filtering_and_lookup_by_symbol_and_uuid() -> None:
    client = TestClient(app)

    crypto = client.get("/api/v1/instruments", params={"asset_class": "crypto"}).json()
    assert [i["symbol"] for i in crypto] == ["BTCUSDT", "ETHUSDT"]

    psx = client.get("/api/v1/instruments", params={"market": "PSX"}).json()
    assert len(psx) == 4

    binance = client.get("/api/v1/instruments", params={"exchange": "BINANCE"}).json()
    assert [i["symbol"] for i in binance] == ["BTCUSDT", "ETHUSDT"]

    inactive = client.get("/api/v1/instruments", params={"is_active": "false"}).json()
    assert inactive == []

    pso = client.get("/api/v1/instruments/pso")
    assert pso.status_code == 200
    pso_id = pso.json()["id"]

    by_uuid = client.get(f"/api/v1/instruments/{pso_id}")
    assert by_uuid.status_code == 200
    assert by_uuid.json()["symbol"] == "PSO"

    assert client.get("/api/v1/instruments/AAPL").status_code == 404
    assert client.get("/api/v1/instruments/UNKNOWN").status_code == 404


# ---------------------------------------------------------------------------
# 2. Deterministic Lexicographic Cursor Pagination
# ---------------------------------------------------------------------------


def test_cursor_round_trip_and_strict_binding_checks() -> None:
    ds_id = uuid4()
    fhash = compute_filter_hash({"mode": "eligible", "start_utc": None})

    tok_row = encode_cursor(
        scope_id=ds_id,
        order_by="source_row",
        direction="asc",
        filter_hash=fhash,
        last_source_row_number=42,
    )
    decoded = decode_cursor(
        tok_row,
        expected_scope_id=ds_id,
        expected_order_by="source_row",
        expected_direction="asc",
        expected_filter_hash=fhash,
    )
    assert decoded.last_source_row_number == 42

    tok_ts = encode_cursor(
        scope_id=ds_id,
        order_by="ts_utc",
        direction="desc",
        filter_hash=fhash,
        last_source_row_number=7,
        last_ts_utc=UTC_NOW,
    )
    decoded_ts = decode_cursor(
        tok_ts,
        expected_scope_id=ds_id,
        expected_order_by="ts_utc",
        expected_direction="desc",
        expected_filter_hash=fhash,
    )
    assert decoded_ts.last_ts_utc == UTC_NOW
    assert decoded_ts.last_source_row_number == 7

    tok_date = encode_cursor(
        scope_id=ds_id,
        order_by="session_date",
        direction="asc",
        filter_hash=fhash,
        last_source_row_number=3,
        last_session_date=date(2026, 12, 22),
    )
    decoded_date = decode_cursor(
        tok_date,
        expected_scope_id=ds_id,
        expected_order_by="session_date",
        expected_direction="asc",
        expected_filter_hash=fhash,
    )
    assert decoded_date.last_session_date == date(2026, 12, 22)

    # Reject malformed or mismatched cursors
    with pytest.raises(CursorValidationError, match="Malformed"):
        decode_cursor(
            "!!!not-base64!!!",
            expected_scope_id=ds_id,
            expected_order_by="source_row",
            expected_direction="asc",
            expected_filter_hash=fhash,
        )
    with pytest.raises(CursorValidationError, match="resource"):
        decode_cursor(
            tok_row,
            expected_scope_id=uuid4(),
            expected_order_by="source_row",
            expected_direction="asc",
            expected_filter_hash=fhash,
        )
    with pytest.raises(CursorValidationError, match="order_by"):
        decode_cursor(
            tok_row,
            expected_scope_id=ds_id,
            expected_order_by="ts_utc",
            expected_direction="asc",
            expected_filter_hash=fhash,
        )
    with pytest.raises(CursorValidationError, match="direction"):
        decode_cursor(
            tok_row,
            expected_scope_id=ds_id,
            expected_order_by="source_row",
            expected_direction="desc",
            expected_filter_hash=fhash,
        )
    with pytest.raises(CursorValidationError, match="filters"):
        decode_cursor(
            tok_row,
            expected_scope_id=ds_id,
            expected_order_by="source_row",
            expected_direction="asc",
            expected_filter_hash=compute_filter_hash({"mode": "raw"}),
        )


# ---------------------------------------------------------------------------
# 3. Market Data API Routes (with DI service override) & Service Validation
# ---------------------------------------------------------------------------


def test_csv_import_validation_rejects_bad_temporal_oversized_and_bad_scope() -> None:
    svc = MarketDataApiService(MagicMock())

    base_req = CsvImportRequest(
        instrument="PSO",
        file_name="../../evil.csv",
        csv_content="Date,Open,High,Low,Close,Volume\n2026-12-22T10:00:00Z,100,105,99,102,10\n",
        temporal_class=TemporalClass.NOT_APPLICABLE,
        column_mapping=CsvColumnMappingPayload(
            timestamp="Date", open="Open", high="High", low="Low", close="Close", volume="Volume"
        ),
        rights_attestation=CsvRightsAttestationPayload(
            scope="internal_research_only", actor="owner"
        ),
    )
    with pytest.raises(ApiServiceError) as exc_info:
        svc.import_csv(base_req)
    assert exc_info.value.status_code == 422
    assert exc_info.value.error_code == "INVALID_TEMPORAL_CLASS"

    oversized_req = base_req.model_copy(
        update={
            "temporal_class": TemporalClass.HISTORICAL,
            "csv_content": "a" * (DEFAULT_MAX_FILE_BYTES + 1),
        }
    )
    with pytest.raises(ApiServiceError) as exc_info:
        svc.import_csv(oversized_req)
    assert exc_info.value.status_code == 413

    bad_scope_req = base_req.model_copy(
        update={
            "temporal_class": TemporalClass.HISTORICAL,
            "rights_attestation": CsvRightsAttestationPayload(
                scope="commercial_redistribution", actor="owner"
            ),
        }
    )
    with pytest.raises(ApiServiceError) as exc_info:
        svc.import_csv(bad_scope_req)
    assert exc_info.value.status_code == 422

    unknown_inst_req = base_req.model_copy(
        update={"instrument": "AAPL", "temporal_class": TemporalClass.HISTORICAL}
    )
    with pytest.raises(ApiServiceError) as exc_info:
        svc.import_csv(unknown_inst_req)
    assert exc_info.value.status_code == 404


def test_csv_and_synthetic_api_endpoints_and_openapi_registration() -> None:
    ds_id = uuid4()
    job_id = uuid4()
    prov_id = uuid4()
    fake_svc = MagicMock(spec=MarketDataApiService)

    fake_svc.import_csv.return_value = ImportDatasetResponse(
        job_id=job_id,
        already_existed=False,
        job_status=ImportJobStatus.COMPLETED,
        dataset_id=ds_id,
        instrument_symbol="PSO",
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        validation_outcome=ValidationOutcome.VALID,
        observations_persisted=1,
        accepted_count=1,
        analytical_eligible=True,
    )
    fake_svc.generate_synthetic.return_value = ImportDatasetResponse(
        job_id=job_id,
        already_existed=False,
        job_status=ImportJobStatus.COMPLETED,
        dataset_id=ds_id,
        instrument_symbol="BTCUSDT",
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
        is_synthetic=True,
        synthetic_notice=SYNTHETIC_NOTICE,
        validation_outcome=ValidationOutcome.VALID,
        observations_persisted=5,
        accepted_count=5,
        analytical_eligible=True,
    )
    fake_svc.list_datasets.return_value = DatasetPageDTO(items=[], next_cursor=None, limit=50)
    fake_svc.get_dataset.return_value = DatasetDetailDTO(
        id=ds_id,
        version_number=1,
        instrument_id=uuid4(),
        provider_id=prov_id,
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
        is_synthetic=True,
        synthetic_notice=SYNTHETIC_NOTICE,
        frequency=Frequency.D1,
        adjustment_method=AdjustmentMethod.RAW,
        quote_currency="USDT",
        effective_source_timezone="UTC",
        effective_calendar_id="uniform_utc_no_exchange_calendar",
        effective_bar_label_convention=BarLabelConvention.OPEN,
        effective_bar_convention_status=BarConventionStatus.CONFIRMED,
        content_hash="a" * 64,
        retrieved_at=UTC_NOW,
        current_data_status=ValidationOutcome.VALID,
        analytical_eligible=True,
    )
    fake_svc.get_quality_report.return_value = QualityReportDTO(
        dataset_id=ds_id,
        outcome=ValidationOutcome.VALID,
        analytical_eligible=True,
    )
    fake_svc.get_validation_history.return_value = [
        ValidationHistoryItemDTO(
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
    ]
    fake_svc.list_import_jobs.return_value = ImportJobPageDTO(items=[], limit=50)
    fake_svc.get_import_job.return_value = ImportJobDTO(
        id=job_id,
        dataset_id=ds_id,
        provider_id=prov_id,
        status=ImportJobStatus.COMPLETED,
        rows_received=5,
        rows_accepted=5,
        rows_rejected=0,
        retry_count=1,
        created_at=UTC_NOW,
        completed_at=UTC_NOW,
    )
    fake_svc.import_csv_bytes.return_value = fake_svc.import_csv.return_value
    fake_svc.get_instrument_observations.return_value = ObservationPageDTO(
        dataset_id=ds_id,
        mode="eligible",
        order_by="ts_utc",
        direction="asc",
        is_synthetic=True,
        synthetic_notice=SYNTHETIC_NOTICE,
        analytical_eligible=True,
        items=[],
        next_cursor=None,
        limit=1000,
    )
    fake_svc.get_observations.return_value = ObservationPageDTO(
        dataset_id=ds_id,
        mode="eligible",
        order_by="ts_utc",
        direction="asc",
        is_synthetic=True,
        synthetic_notice=SYNTHETIC_NOTICE,
        analytical_eligible=True,
        items=[],
        next_cursor=None,
        limit=1000,
    )

    app.dependency_overrides[get_market_data_service] = lambda: fake_svc
    try:
        client = TestClient(app)

        # OpenAPI includes all Step 2.7 routes
        paths = client.get("/openapi.json").json()["paths"]
        assert "/api/v1/instruments" in paths
        assert "/api/v1/instruments/{identifier}" in paths
        assert "/api/v1/datasets/csv/upload" in paths
        assert "/api/v1/datasets/csv/import" in paths
        assert "/api/v1/datasets/synthetic" in paths
        assert "/api/v1/datasets" in paths
        assert "/api/v1/datasets/{dataset_id}" in paths
        assert "/api/v1/datasets/{dataset_id}/quality-report" in paths
        assert "/api/v1/datasets/{dataset_id}/validation-history" in paths
        assert "/api/v1/datasets/{dataset_id}/observations" in paths
        assert "/api/v1/instruments/{identifier}/observations" in paths
        assert "/api/v1/import-jobs" in paths
        assert "/api/v1/import-jobs/{job_id}" in paths

        # Genuine multipart/form-data CSV upload
        upload_resp = client.post(
            "/api/v1/datasets/csv/upload",
            headers={"Idempotency-Key": "req-upload-1"},
            files={
                "file": (
                    "../../pso.csv",
                    b"Date,Open,High,Low,Close,Volume\n2026-12-22T10:00:00Z,100,105,99,102,10\n",
                    "text/csv",
                )
            },
            data={
                "instrument": "PSO",
                "temporal_class": "historical",
                "timestamp_col": "Date",
                "open_col": "Open",
                "high_col": "High",
                "low_col": "Low",
                "close_col": "Close",
                "volume_col": "Volume",
                "attestation_scope": "internal_research_only",
                "attestation_actor": "owner",
            },
        )
        assert upload_resp.status_code == 201
        assert fake_svc.import_csv_bytes.call_args.kwargs["idempotency_key"] == "req-upload-1"

        # Instrument-scoped observations
        inst_obs = client.get("/api/v1/instruments/PSO/observations?frequency=1d")
        assert inst_obs.status_code == 200
        assert inst_obs.json()["mode"] == "eligible"

        # Oversized streaming multipart upload rejected with 413
        big_resp = client.post(
            "/api/v1/datasets/csv/upload",
            files={"file": ("big.csv", b"a" * (DEFAULT_MAX_FILE_BYTES + 1), "text/csv")},
            data={
                "instrument": "PSO",
                "temporal_class": "historical",
                "timestamp_col": "Date",
                "open_col": "Open",
                "high_col": "High",
                "low_col": "Low",
                "close_col": "Close",
                "attestation_scope": "internal_research_only",
                "attestation_actor": "owner",
            },
        )
        assert big_resp.status_code == 413

        csv_resp = client.post(
            "/api/v1/datasets/csv/import",
            headers={"Idempotency-Key": "req-csv-1"},
            json={
                "instrument": "PSO",
                "file_name": "pso.csv",
                "csv_content": "Date,Open,High,Low,Close,Volume\n2026-12-22T10:00:00Z,100,105,99,102,10\n",
                "temporal_class": "historical",
                "column_mapping": {
                    "timestamp": "Date",
                    "open": "Open",
                    "high": "High",
                    "low": "Low",
                    "close": "Close",
                    "volume": "Volume",
                },
                "rights_attestation": {
                    "scope": "internal_research_only",
                    "actor": "owner",
                },
            },
        )
        assert csv_resp.status_code == 201
        assert csv_resp.json()["is_synthetic"] is False
        assert fake_svc.import_csv.call_args.kwargs["idempotency_key"] == "req-csv-1"

        synth_resp = client.post(
            "/api/v1/datasets/synthetic",
            json={
                "instrument": "BTCUSDT",
                "starting_price": 50000.0,
                "mu_annual": 0.05,
                "sigma_annual": 0.4,
                "periods_per_year": 365.0,
                "n_bars": 5,
                "frequency": "1d",
                "seed": 42,
                "start_ts_utc": "2026-12-22T00:00:00Z",
            },
        )
        assert synth_resp.status_code == 201
        assert synth_resp.json()["is_synthetic"] is True
        assert synth_resp.json()["synthetic_notice"] == SYNTHETIC_NOTICE

        # Missing explicit seed rejected by Pydantic (422)
        bad_synth = client.post(
            "/api/v1/datasets/synthetic",
            json={
                "instrument": "BTCUSDT",
                "starting_price": 50000.0,
                "mu_annual": 0.05,
                "sigma_annual": 0.4,
                "periods_per_year": 365.0,
                "n_bars": 5,
                "frequency": "1d",
                "start_ts_utc": "2026-12-22T00:00:00Z",
            },
        )
        assert bad_synth.status_code == 422

        assert client.get("/api/v1/datasets").status_code == 200
        assert client.get(f"/api/v1/datasets/{ds_id}").status_code == 200
        assert client.get(f"/api/v1/datasets/{ds_id}/quality-report").status_code == 200
        hist_resp = client.get(f"/api/v1/datasets/{ds_id}/validation-history")
        assert hist_resp.status_code == 200
        assert len(hist_resp.json()) == 1
        assert client.get("/api/v1/import-jobs").status_code == 200
        job_resp = client.get(f"/api/v1/import-jobs/{job_id}")
        assert job_resp.status_code == 200
        assert job_resp.json()["status"] == "completed"
        obs_resp = client.get(f"/api/v1/datasets/{ds_id}/observations")
        assert obs_resp.status_code == 200
        assert obs_resp.json()["mode"] == "eligible"
    finally:
        app.dependency_overrides.clear()


def test_synthetic_service_reuses_deterministic_provider() -> None:
    req = SyntheticDatasetApiRequest(
        instrument="ETHUSDT",
        starting_price=3000.0,
        mu_annual=0.0,
        sigma_annual=0.3,
        periods_per_year=365.0,
        n_bars=4,
        frequency=Frequency.D1,
        seed=1234,
        start_ts_utc=UTC_NOW,
    )
    svc = MarketDataApiService(MagicMock())
    captured_reports = []

    def _capture_persist(*, job_id, dataset, provenance, report):
        captured_reports.append((dataset, provenance, report))
        from quantlab.api.services.market_data_persistence import PersistDatasetResult

        return PersistDatasetResult(
            job_id=job_id,
            dataset_id=dataset.id,
            validation_result_id=report.validation_result.id,
            terminal_status=ImportJobStatus.COMPLETED,
            observations_persisted=len(report.observations),
            issues_persisted=len(report.issues),
        )

    from quantlab.api.services.market_data_persistence import ImportRegistrationResult

    with (
        patch.object(svc, "_resolve_provider_id", return_value=uuid4()),
        patch.object(
            svc._persistence,
            "register_import_job",
            return_value=ImportRegistrationResult(
                job_id=uuid4(),
                already_existed=False,
                status=ImportJobStatus.PENDING,
                dataset_id=None,
            ),
        ),
        patch.object(svc._persistence, "persist_validated_dataset", side_effect=_capture_persist),
    ):
        r1 = svc.generate_synthetic(req)
        r2 = svc.generate_synthetic(req)

    assert r1.is_synthetic is True
    assert r2.is_synthetic is True
    assert r1.synthetic_notice == SYNTHETIC_NOTICE
    assert r1.observations_persisted == 4
    ds1, pr1, rep1 = captured_reports[0]
    ds2, _pr2, rep2 = captured_reports[1]
    assert ds1.content_hash == ds2.content_hash
    assert pr1.is_synthetic is True
    assert [o.observation.close for o in rep1.observations] == [
        o.observation.close for o in rep2.observations
    ]
