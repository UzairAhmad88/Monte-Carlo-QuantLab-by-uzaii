"""Zero-infrastructure contract tests for Step 2.2 provider architecture."""

from datetime import datetime, timedelta, timezone
import json
import math
from types import MappingProxyType
import uuid

import pytest
from pydantic import ValidationError

from quantlab.market_data.providers import (
    AuthenticationError,
    BaseDataProvider,
    DataUnavailableError,
    EntitlementRestrictedError,
    HistoricalBarFetcher,
    HistoricalOhlcvAcquisitionResult,
    HistoricalOhlcvRequest,
    InvalidSourceMetadataError,
    MalformedResponseError,
    NetworkTimeoutError,
    ProviderCapabilities,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    RawBarRecord,
    SymbolMapping,
    UnsupportedFrequencyError,
    UnsupportedInstrumentError,
    check_production_entitlement,
    freeze_json_value,
    resolve_explicit_metadata,
    serialize_canonical_json,
    to_json_compatible,
)
from quantlab.schemas import (
    AvailabilityStatus,
    BarConventionStatus,
    BarLabelConvention,
    DataOrigin,
    Frequency,
    LicenceStatus,
    TemporalClass,
    resolve_legacy_data_kind,
    validate_classification_invariants,
)

UTC_START = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
UTC_END = datetime(2026, 12, 22, 0, 0, 0, tzinfo=timezone.utc)


def _make_mapping(**overrides: object) -> SymbolMapping:
    data: dict[str, object] = {
        "instrument_id": uuid.uuid4(),
        "canonical_symbol": "PSO",
        "provider_code": "fake_vendor",
        "provider_symbol": "PSX:PSO",
        "declared_source_timezone": "Asia/Karachi",
        "bar_label_convention": BarLabelConvention.UNCONFIRMED,
        "bar_convention_status": BarConventionStatus.UNCONFIRMED,
    }
    data.update(overrides)
    return SymbolMapping(**data)


class _DummyUploadOnlyProvider(BaseDataProvider):
    @property
    def provider_code(self) -> str:
        return "csv_upload_dummy"

    @property
    def default_origin(self) -> DataOrigin:
        return DataOrigin.USER_CSV

    @property
    def licence_status(self) -> LicenceStatus:
        return LicenceStatus.NOT_REQUIRED

    def describe_capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_code=self.provider_code,
            default_origin=self.default_origin,
            licence_status=self.licence_status,
            supported_frequencies=frozenset({Frequency.D1}),
            supports_historical_fetch=False,
            supports_file_upload=True,
            supports_volume=True,
            requires_auth=False,
        )


class _DummyHistoricalFetcher(HistoricalBarFetcher):
    def __init__(self, licence_status: LicenceStatus = LicenceStatus.CLEARED) -> None:
        self._licence_status = licence_status

    @property
    def provider_code(self) -> str:
        return "fake_vendor"

    @property
    def default_origin(self) -> DataOrigin:
        return DataOrigin.LICENSED_VENDOR

    @property
    def licence_status(self) -> LicenceStatus:
        return self._licence_status

    def describe_capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_code=self.provider_code,
            default_origin=self.default_origin,
            licence_status=self._licence_status,
            supported_frequencies=frozenset({Frequency.D1}),
            supported_markets=frozenset({"PSX"}),
            supports_historical_fetch=True,
            supports_file_upload=False,
            supports_volume=True,
            requires_auth=True,
            max_rows_per_request=1000,
        )

    def fetch_historical_ohlcv(
        self, request: HistoricalOhlcvRequest
    ) -> HistoricalOhlcvAcquisitionResult:
        if request.mapping.canonical_symbol != "PSO":
            raise UnsupportedInstrumentError(
                f"Unmapped symbol: {request.mapping.canonical_symbol}",
                provider_code=self.provider_code,
            )
        return HistoricalOhlcvAcquisitionResult(
            provider_code=self.provider_code,
            mapping=request.mapping,
            data_origin=self.default_origin,
            temporal_class=request.temporal_class,
            is_synthetic=False,
            frequency=request.frequency,
            retrieved_at=UTC_END,
            source_timezone=request.mapping.declared_source_timezone,
            bar_label_convention=request.mapping.bar_label_convention,
            bar_convention_status=request.mapping.bar_convention_status,
            raw_bars=(
                RawBarRecord(
                    source_row_number=1,
                    source_timestamp="2026-12-22T15:00:00+05:00",
                    payload={"open": "100.50", "high": "90.00", "low": "110.00", "close": "102.00"},
                ),
            ),
            source_metadata={"endpoint": "bars", "nested": {"ok": True}},
        )


# ---------------------------------------------------------------------------
# 1. Shared authoritative classification helper
# ---------------------------------------------------------------------------


def test_shared_classification_helper_public_export() -> None:
    validate_classification_invariants(DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, True)
    validate_classification_invariants(DataOrigin.USER_CSV, TemporalClass.HISTORICAL, False)

    with pytest.raises(ValueError, match="requires is_synthetic=True"):
        validate_classification_invariants(DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, False)
    with pytest.raises(ValueError, match="requires temporal_class='not_applicable'"):
        validate_classification_invariants(DataOrigin.SYNTHETIC, TemporalClass.HISTORICAL, True)
    with pytest.raises(ValueError, match="cannot have is_synthetic=True"):
        validate_classification_invariants(DataOrigin.PROVIDER_API, TemporalClass.LIVE, True)
    with pytest.raises(ValueError, match="explicit applicable temporal_class"):
        validate_classification_invariants(
            DataOrigin.LICENSED_VENDOR, TemporalClass.NOT_APPLICABLE, False
        )

    assert resolve_legacy_data_kind("synthetic") == (
        DataOrigin.SYNTHETIC,
        TemporalClass.NOT_APPLICABLE,
        True,
    )
    with pytest.raises(ValueError, match="Ambiguous legacy data_kind"):
        resolve_legacy_data_kind("historical")


@pytest.mark.parametrize(
    ("bad_origin", "bad_temporal", "bad_synth"),
    [
        ("synthetic", TemporalClass.NOT_APPLICABLE, True),
        (None, TemporalClass.HISTORICAL, False),
        (123, TemporalClass.HISTORICAL, False),
        (DataOrigin.USER_CSV, "historical", False),
        (DataOrigin.USER_CSV, None, False),
        (DataOrigin.USER_CSV, 42, False),
        (DataOrigin.SYNTHETIC, TemporalClass.NOT_APPLICABLE, 1),
        (DataOrigin.USER_CSV, TemporalClass.HISTORICAL, 0),
        (DataOrigin.USER_CSV, TemporalClass.HISTORICAL, "false"),
        (DataOrigin.USER_CSV, TemporalClass.HISTORICAL, None),
    ],
)
def test_classification_helper_and_entitlement_reject_invalid_runtime_types(
    bad_origin: object, bad_temporal: object, bad_synth: object
) -> None:
    with pytest.raises(ValueError):
        validate_classification_invariants(
            bad_origin, bad_temporal, bad_synth  # type: ignore[arg-type]
        )
    with pytest.raises(EntitlementRestrictedError) as exc_info:
        check_production_entitlement(
            provider_code="test_provider",
            licence_status=LicenceStatus.CLEARED,
            availability=AvailabilityStatus.ENABLED,
            data_origin=bad_origin,  # type: ignore[arg-type]
            temporal_class=bad_temporal,  # type: ignore[arg-type]
            is_synthetic=bad_synth,  # type: ignore[arg-type]
        )
    assert exc_info.value.retryable is False


# ---------------------------------------------------------------------------
# 2. Provider contract & capability separation
# ---------------------------------------------------------------------------


def test_capability_split_upload_provider_without_fetch() -> None:
    provider = _DummyUploadOnlyProvider()
    assert isinstance(provider, BaseDataProvider)
    assert not isinstance(provider, HistoricalBarFetcher)
    caps = provider.describe_capabilities()
    assert caps.supports_file_upload is True
    assert caps.supports_historical_fetch is False


def test_historical_fetcher_and_symbol_mapping() -> None:
    fetcher = _DummyHistoricalFetcher()
    req = HistoricalOhlcvRequest(
        mapping=_make_mapping(),
        start_utc=UTC_START,
        end_utc=UTC_END,
        frequency=Frequency.D1,
        temporal_class=TemporalClass.HISTORICAL,
    )
    result = fetcher.fetch_historical_ohlcv(req)
    assert result.mapping.provider_symbol == "PSX:PSO"
    assert result.raw_bars[0].source_timestamp == "2026-12-22T15:00:00+05:00"

    unmapped_req = HistoricalOhlcvRequest(
        mapping=_make_mapping(canonical_symbol="UNKNOWN"),
        start_utc=UTC_START,
        end_utc=UTC_END,
        frequency=Frequency.D1,
        temporal_class=TemporalClass.HISTORICAL,
    )
    with pytest.raises(UnsupportedInstrumentError) as exc_info:
        fetcher.fetch_historical_ohlcv(unmapped_req)
    assert exc_info.value.retryable is False
    assert exc_info.value.error_code == "UNSUPPORTED_INSTRUMENT"


def test_request_window_and_convention_validation() -> None:
    with pytest.raises(ValidationError):
        HistoricalOhlcvRequest(
            mapping=_make_mapping(),
            start_utc=UTC_END,
            end_utc=UTC_START,
            frequency=Frequency.D1,
            temporal_class=TemporalClass.HISTORICAL,
        )
    with pytest.raises(ValidationError):
        HistoricalOhlcvRequest(
            mapping=_make_mapping(),
            start_utc=datetime(2026, 12, 1),  # naive
            end_utc=UTC_END,
            frequency=Frequency.D1,
            temporal_class=TemporalClass.HISTORICAL,
        )
    with pytest.raises(ValidationError):
        _make_mapping(
            bar_label_convention=BarLabelConvention.UNCONFIRMED,
            bar_convention_status=BarConventionStatus.CONFIRMED,
        )
    with pytest.raises(ValidationError):
        _make_mapping(
            bar_label_convention=BarLabelConvention.CLOSE,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
        )


# ---------------------------------------------------------------------------
# 3. Licensing vs technical capability
# ---------------------------------------------------------------------------


def test_licensing_separate_from_technical_capabilities() -> None:
    restricted = _DummyHistoricalFetcher(licence_status=LicenceStatus.INTERNAL_ONLY)
    assert restricted.describe_capabilities().supports_historical_fetch is True

    # Real data allowlist: ONLY CLEARED + ENABLED passes
    check_production_entitlement(
        provider_code="cleared_vendor",
        licence_status=LicenceStatus.CLEARED,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.LICENSED_VENDOR,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
    )

    # Real data denied for every other licence_status or availability or invalid value
    for bad_licence in (
        LicenceStatus.PENDING,
        LicenceStatus.INTERNAL_ONLY,
        LicenceStatus.NOT_REQUIRED,
        "expired",
        "revoked",
        "unknown",
        None,
    ):
        with pytest.raises(EntitlementRestrictedError) as exc_info:
            check_production_entitlement(
                provider_code="real_vendor",
                licence_status=bad_licence,  # type: ignore[arg-type]
                availability=AvailabilityStatus.ENABLED,
                data_origin=DataOrigin.LICENSED_VENDOR,
                temporal_class=TemporalClass.HISTORICAL,
                is_synthetic=False,
            )
        assert exc_info.value.retryable is False

    for bad_avail in (AvailabilityStatus.PENDING_LICENCE, AvailabilityStatus.DISABLED, "unknown", None):
        with pytest.raises(EntitlementRestrictedError):
            check_production_entitlement(
                provider_code="real_vendor",
                licence_status=LicenceStatus.CLEARED,
                availability=bad_avail,  # type: ignore[arg-type]
                data_origin=DataOrigin.LICENSED_VENDOR,
                temporal_class=TemporalClass.HISTORICAL,
                is_synthetic=False,
            )

    # Synthetic data allowlist: ONLY NOT_REQUIRED + ENABLED + valid synthetic invariants
    check_production_entitlement(
        provider_code="synthetic",
        licence_status=LicenceStatus.NOT_REQUIRED,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
        is_synthetic=True,
    )

    for bad_synth_lic in (LicenceStatus.CLEARED, LicenceStatus.PENDING, LicenceStatus.INTERNAL_ONLY, "expired"):
        with pytest.raises(EntitlementRestrictedError):
            check_production_entitlement(
                provider_code="synthetic",
                licence_status=bad_synth_lic,  # type: ignore[arg-type]
                availability=AvailabilityStatus.ENABLED,
                data_origin=DataOrigin.SYNTHETIC,
                temporal_class=TemporalClass.NOT_APPLICABLE,
                is_synthetic=True,
            )

    # Contradictory synthetic classification fails closed
    with pytest.raises(EntitlementRestrictedError):
        check_production_entitlement(
            provider_code="synthetic",
            licence_status=LicenceStatus.NOT_REQUIRED,
            availability=AvailabilityStatus.ENABLED,
            data_origin=DataOrigin.USER_CSV,
            temporal_class=TemporalClass.HISTORICAL,
            is_synthetic=True,
        )
    with pytest.raises(EntitlementRestrictedError):
        check_production_entitlement(
            provider_code="synthetic",
            licence_status=LicenceStatus.NOT_REQUIRED,
            availability=AvailabilityStatus.ENABLED,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.HISTORICAL,
            is_synthetic=True,
        )


# ---------------------------------------------------------------------------
# 4. Typed error hierarchy, retryability & secret redaction
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("exc_cls", "expected_code", "expected_retryable"),
    [
        (AuthenticationError, "AUTH_FAILED", False),
        (EntitlementRestrictedError, "ENTITLEMENT_RESTRICTED", False),
        (UnsupportedInstrumentError, "UNSUPPORTED_INSTRUMENT", False),
        (UnsupportedFrequencyError, "UNSUPPORTED_FREQUENCY", False),
        (InvalidSourceMetadataError, "INVALID_SOURCE_METADATA", False),
        (MalformedResponseError, "MALFORMED_RESPONSE", False),
        (DataUnavailableError, "DATA_UNAVAILABLE", False),
        (RateLimitError, "RATE_LIMITED", True),
        (NetworkTimeoutError, "NETWORK_TIMEOUT", True),
        (ProviderUnavailableError, "PROVIDER_UNAVAILABLE", True),
    ],
)
def test_error_codes_and_retryability(
    exc_cls: type[ProviderError], expected_code: str, expected_retryable: bool
) -> None:
    err = exc_cls(
        "boom",
        provider_code="binance",
        details={
            "api_key": "super-secret",
            "authorization": "Bearer abc",
            "status_code": 429,
        },
    )
    assert err.error_code == expected_code
    assert err.retryable is expected_retryable
    assert err.details["api_key"] == "[REDACTED]"
    assert err.details["authorization"] == "[REDACTED]"
    assert err.details["status_code"] == 429
    assert "super-secret" not in str(err)


def test_rate_limit_retry_after_validation() -> None:
    err = RateLimitError("slow down", retry_after_seconds=2.5)
    assert err.retry_after_seconds == 2.5
    assert RateLimitError("slow down").retry_after_seconds is None

    for bad in (-1, math.nan, math.inf, True, "5"):
        with pytest.raises(ValueError, match="retry_after_seconds"):
            RateLimitError("slow down", retry_after_seconds=bad)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 5. Deeply immutable raw payloads & strict JSON scalar validation
# ---------------------------------------------------------------------------


def test_recursive_immutability_and_insertion_order() -> None:
    rec = RawBarRecord(
        source_row_number=1,
        source_timestamp="2026-12-22",
        payload={"z": "100.50", "a": {"nested": [1, {"deep": "NaN"}]}},
    )
    assert isinstance(rec.payload, MappingProxyType)
    assert list(rec.payload.keys()) == ["z", "a"]  # insertion order preserved
    assert isinstance(rec.payload["a"], MappingProxyType)
    assert isinstance(rec.payload["a"]["nested"], tuple)
    assert rec.payload["a"]["nested"][1]["deep"] == "NaN"  # numeric string preserved verbatim

    with pytest.raises(ValidationError):
        rec.source_row_number = 2  # type: ignore[misc]
    with pytest.raises(TypeError):
        rec.payload["z"] = "999"  # type: ignore[index]
    with pytest.raises(TypeError):
        rec.payload["a"]["nested"] = ()  # type: ignore[index]


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"val": float("nan")},
        {"val": float("inf")},
        {"val": float("-inf")},
        {"nested": {"arr": [1, {"x": float("nan")}]}},
        {123: "non-string-key"},
        {"raw": b"bytes"},
        {"ts": datetime(2026, 12, 22, tzinfo=timezone.utc)},
        {"obj": object()},
    ],
)
def test_strict_json_rejects_non_finite_and_unsupported_values(bad_payload: dict[str, object]) -> None:
    with pytest.raises(MalformedResponseError) as exc_info:
        RawBarRecord(
            source_row_number=1,
            source_timestamp="2026-12-22",
            payload=bad_payload,  # type: ignore[arg-type]
        )
    assert exc_info.value.retryable is False


# ---------------------------------------------------------------------------
# 6. Serialization helper (deterministic, non-mutating, strict allow_nan=False)
# ---------------------------------------------------------------------------


def test_serialization_helper_is_deterministic_and_non_mutating() -> None:
    rec = RawBarRecord(
        source_row_number=1,
        source_timestamp="2026-12-22",
        payload={"z": 1, "a": [2, {"d": 3, "b": 4}]},
    )
    plain = to_json_compatible(rec.payload)
    assert isinstance(plain, dict)
    assert isinstance(plain["a"], list)
    plain["z"] = 999  # mutate copy only
    assert rec.payload["z"] == 1  # original frozen record untouched

    canonical = serialize_canonical_json(rec.payload)
    assert canonical == '{"a":[2,{"b":4,"d":3}],"z":1}'
    assert json.loads(canonical) == {"a": [2, {"b": 4, "d": 3}], "z": 1}

    with pytest.raises(MalformedResponseError):
        serialize_canonical_json({"bad": float("nan")})
    with pytest.raises(MalformedResponseError):
        freeze_json_value({"bad": float("inf")})


# ---------------------------------------------------------------------------
# 7. Timestamp, timezone, metadata precedence & malformed-record boundaries
# ---------------------------------------------------------------------------


def test_missing_timezone_not_defaulted_and_order_preserved() -> None:
    res = HistoricalOhlcvAcquisitionResult(
        provider_code="fake_vendor",
        mapping=_make_mapping(declared_source_timezone=None),
        data_origin=DataOrigin.USER_CSV,
        temporal_class=TemporalClass.HISTORICAL,
        is_synthetic=False,
        frequency=Frequency.D1,
        retrieved_at=UTC_END,
        source_timezone=None,
        bar_label_convention=BarLabelConvention.UNCONFIRMED,
        bar_convention_status=BarConventionStatus.UNCONFIRMED,
        raw_bars=(
            RawBarRecord(source_row_number=1, source_timestamp="2026-12-22T15:00:00Z", payload={"close": "10"}),
            RawBarRecord(source_row_number=2, source_timestamp="2026-12-20T15:00:00+05:00", payload={"close": "9"}),
        ),
    )
    # Embedded Z/+05:00 offsets are observation-level info, NOT source_timezone declarations
    assert res.source_timezone is None
    assert [b.source_row_number for b in res.raw_bars] == [1, 2]
    assert [b.source_timestamp for b in res.raw_bars] == [
        "2026-12-22T15:00:00Z",
        "2026-12-20T15:00:00+05:00",
    ]

    with pytest.raises(ValidationError):
        HistoricalOhlcvAcquisitionResult(
            provider_code="fake_vendor",
            mapping=_make_mapping(),
            data_origin=DataOrigin.USER_CSV,
            temporal_class=TemporalClass.HISTORICAL,
            is_synthetic=True,  # contradictory
            frequency=Frequency.D1,
            retrieved_at=UTC_END,
            source_timezone="Asia/Karachi",
            bar_label_convention=BarLabelConvention.CLOSE,
            bar_convention_status=BarConventionStatus.CONFIRMED,
        )


def test_metadata_precedence_and_conflict_rejection() -> None:
    # Matching explicit declarations pass
    assert (
        resolve_explicit_metadata(
            field_name="source_timezone",
            declared_values=[
                ("request", "Asia/Karachi"),
                ("provider", "Asia/Karachi"),
                ("exchange", "Asia/Karachi"),
            ],
        )
        == "Asia/Karachi"
    )
    # Missing higher-priority metadata falls back cleanly
    assert (
        resolve_explicit_metadata(
            field_name="source_timezone",
            declared_values=[("request", None), ("provider", "Asia/Karachi"), ("exchange", None)],
        )
        == "Asia/Karachi"
    )
    # Instrument/exchange fallback where permitted
    assert (
        resolve_explicit_metadata(
            field_name="calendar_id",
            declared_values=[("request", None), ("provider", None), ("exchange", "PSX")],
        )
        == "PSX"
    )
    # All missing remains None (never defaulted to UTC or inferred convention)
    assert (
        resolve_explicit_metadata(
            field_name="bar_label_convention",
            declared_values=[("request", None), ("provider", None)],
        )
        is None
    )
    # Conflicting explicit declarations ALWAYS raise InvalidSourceMetadataError (no override bypass)
    for field_name, v1, v2 in (
        ("source_timezone", "UTC", "Asia/Karachi"),
        ("bar_label_convention", "open", "close"),
        ("calendar_id", "PSX", "CRYPTO_24X7"),
        ("frequency", "1d", "1h"),
    ):
        with pytest.raises(InvalidSourceMetadataError, match=f"Conflicting explicit {field_name}"):
            resolve_explicit_metadata(
                field_name=field_name,
                declared_values=[("request", v1), ("provider", v2)],
            )
    # Verify allow_override bypass parameter was removed
    with pytest.raises(TypeError):
        resolve_explicit_metadata(
            field_name="source_timezone",
            declared_values=[("request", "UTC"), ("provider", "Asia/Karachi")],
            allow_override=True,  # type: ignore[call-arg]
        )
