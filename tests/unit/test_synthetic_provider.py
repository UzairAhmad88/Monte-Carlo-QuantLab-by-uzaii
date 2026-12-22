"""Deterministic unit tests for Step 2.4 synthetic GBM OHLCV provider."""

from datetime import datetime, timedelta, timezone
import math
from types import MappingProxyType
import uuid

import numpy as np
from numpy.random import Generator, PCG64
import pytest
from pydantic import ValidationError

from quantlab.market_data.providers import (
    BaseDataProvider,
    CALENDAR_POLICY,
    DEFAULT_WICK_VOL_RATIO,
    HistoricalBarFetcher,
    MAX_MU_ANNUAL,
    MAX_SEED,
    MAX_SIGMA_ANNUAL,
    MAX_SYNTHETIC_BARS,
    MAX_WICK_VOL_RATIO,
    MalformedResponseError,
    MIN_MU_ANNUAL,
    RNG_ALGORITHM,
    SUPPORTED_SYNTHETIC_FREQUENCIES,
    SYNTHETIC_NOTICE,
    SymbolMapping,
    SyntheticGenerationRequest,
    SyntheticMarketDataProvider,
    UnsupportedFrequencyError,
    check_production_entitlement,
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
)

UTC_START = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
FIXED_GEN_AT = datetime(2026, 12, 22, 12, 0, 0, tzinfo=timezone.utc)


def _make_mapping(**overrides: object) -> SymbolMapping:
    data: dict[str, object] = {
        "instrument_id": uuid.uuid4(),
        "canonical_symbol": "PSO",
        "provider_code": "synthetic_gbm",
        "provider_symbol": "SYNTH:PSO",
        "declared_source_timezone": "UTC",
        "bar_label_convention": BarLabelConvention.OPEN,
        "bar_convention_status": BarConventionStatus.CONFIRMED,
    }
    data.update(overrides)
    return SymbolMapping(**data)


def _make_request(**overrides: object) -> SyntheticGenerationRequest:
    data: dict[str, object] = {
        "mapping": _make_mapping(),
        "starting_price": 100.0,
        "mu_annual": 0.08,
        "sigma_annual": 0.25,
        "periods_per_year": 252.0,
        "n_bars": 20,
        "frequency": Frequency.D1,
        "seed": 42,
        "start_ts_utc": UTC_START,
        "wick_vol_ratio": DEFAULT_WICK_VOL_RATIO,
        "generated_at": FIXED_GEN_AT,
    }
    data.update(overrides)
    return SyntheticGenerationRequest(**data)


# ---------------------------------------------------------------------------
# 13.1 Request validation
# ---------------------------------------------------------------------------


def test_request_defaults_and_seed_boundaries() -> None:
    req = _make_request(seed=0)
    assert req.seed == 0
    assert req.wick_vol_ratio == 0.25
    assert req.calendar_policy == CALENDAR_POLICY

    req_max = _make_request(seed=MAX_SEED)
    assert req_max.seed == MAX_SEED

    # Non-UTC aware datetime is normalized cleanly to UTC
    pkt = datetime(2026, 12, 1, 5, 0, 0, tzinfo=timezone(timedelta(hours=5)))
    assert _make_request(start_ts_utc=pkt).start_ts_utc == UTC_START


@pytest.mark.parametrize("bad_seed", [None, True, False, -1, MAX_SEED + 1, 3.5, "42"])
def test_invalid_seed_rejected(bad_seed: object) -> None:
    with pytest.raises(ValidationError):
        _make_request(seed=bad_seed)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("starting_price", 0.0),
        ("starting_price", -10.0),
        ("starting_price", math.nan),
        ("starting_price", math.inf),
        ("starting_price", True),
        ("mu_annual", MIN_MU_ANNUAL - 0.1),
        ("mu_annual", MAX_MU_ANNUAL + 0.1),
        ("mu_annual", math.nan),
        ("sigma_annual", -0.01),
        ("sigma_annual", MAX_SIGMA_ANNUAL + 0.01),
        ("sigma_annual", math.inf),
        ("periods_per_year", 0.0),
        ("periods_per_year", -252.0),
        ("periods_per_year", math.nan),
        ("wick_vol_ratio", -0.01),
        ("wick_vol_ratio", MAX_WICK_VOL_RATIO + 0.01),
        ("wick_vol_ratio", math.inf),
        ("n_bars", 0),
        ("n_bars", MAX_SYNTHETIC_BARS + 1),
        ("n_bars", True),
        ("start_ts_utc", datetime(2026, 12, 1, 0, 0, 0)),  # naive
        ("calendar_policy", "PSX_TRADING_CALENDAR"),
    ],
)
def test_invalid_request_parameters_rejected(field: str, bad_value: object) -> None:
    with pytest.raises(ValidationError):
        _make_request(**{field: bad_value})


# ---------------------------------------------------------------------------
# 13.2 Mathematical correctness (GBM Option A + half-normal wicks)
# ---------------------------------------------------------------------------


def test_zero_volatility_deterministic_path_and_zero_wicks() -> None:
    s0, mu, ppy, n = 100.0, 0.12, 252.0, 10
    dt = 1.0 / ppy
    res = SyntheticMarketDataProvider().generate_ohlcv(
        _make_request(starting_price=s0, mu_annual=mu, sigma_annual=0.0, periods_per_year=ppy, n_bars=n)
    )
    prev_close = s0
    for idx, bar in enumerate(res.raw_bars, start=1):
        o, h, l, c = (float(bar.payload[k]) for k in ("open", "high", "low", "close"))
        expected_c = s0 * math.exp(mu * idx * dt)
        assert o == pytest.approx(prev_close, rel=1e-12)
        assert c == pytest.approx(expected_c, rel=1e-12)
        assert h == pytest.approx(max(o, c), rel=1e-15)
        assert l == pytest.approx(min(o, c), rel=1e-15)
        assert bar.payload["volume"] is None
        prev_close = c


def test_exact_option_a_arithmetic_drift_and_independent_half_normal_wicks() -> None:
    s0, mu, sigma, ppy, n, wick_ratio, seed = 50.0, 0.08, 0.30, 365.0, 5, 0.25, 777
    res = SyntheticMarketDataProvider().generate_ohlcv(
        _make_request(
            starting_price=s0,
            mu_annual=mu,
            sigma_annual=sigma,
            periods_per_year=ppy,
            n_bars=n,
            wick_vol_ratio=wick_ratio,
            seed=seed,
        )
    )

    # Independent reference calculation with exact same PCG64 seed
    rng = Generator(PCG64(seed))
    dt = 1.0 / ppy
    sqrt_dt = math.sqrt(dt)
    z = rng.standard_normal(n)
    step_drift = (mu - 0.5 * sigma * sigma) * dt
    step_vol = sigma * sqrt_dt
    wick_std = wick_ratio * step_vol
    u = np.abs(rng.normal(0.0, wick_std, n))
    d = np.abs(rng.normal(0.0, wick_std, n))

    expected_c = s0 * np.exp(np.cumsum(step_drift + step_vol * z))
    expected_o = np.concatenate(([s0], expected_c[:-1]))
    expected_h = np.maximum(expected_o, expected_c) * np.exp(u)
    expected_l = np.minimum(expected_o, expected_c) * np.exp(-d)

    for i, bar in enumerate(res.raw_bars):
        o, h, l, c = (float(bar.payload[k]) for k in ("open", "high", "low", "close"))
        assert o == pytest.approx(expected_o[i], rel=1e-15)
        assert h == pytest.approx(expected_h[i], rel=1e-15)
        assert l == pytest.approx(expected_l[i], rel=1e-15)
        assert c == pytest.approx(expected_c[i], rel=1e-15)
        assert l > 0.0
        assert l <= min(o, c)
        assert h >= max(o, c)
        assert l <= h


# ---------------------------------------------------------------------------
# 13.3 Reproducibility & no global RNG state
# ---------------------------------------------------------------------------


def test_reproducibility_and_global_rng_isolation() -> None:
    provider = SyntheticMarketDataProvider()
    req = _make_request(seed=12345, n_bars=15)

    np.random.seed(999)
    before = np.random.random(3)
    np.random.seed(999)

    r1 = provider.generate_ohlcv(req)
    after = np.random.random(3)
    assert np.array_equal(before, after)

    r2 = provider.generate_ohlcv(req)
    assert r1.raw_bars == r2.raw_bars
    assert serialize_canonical_json(r1.source_metadata) == serialize_canonical_json(
        r2.source_metadata
    )

    r_diff = provider.generate_ohlcv(_make_request(seed=12346, n_bars=15))
    assert r1.raw_bars != r_diff.raw_bars
    assert r1.source_metadata["rng_algorithm"] == RNG_ALGORITHM == "PCG64"
    assert r1.source_metadata["numpy_version"] == np.__version__


# ---------------------------------------------------------------------------
# 13.4 Timestamps & frequencies
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("freq", "expected_delta"),
    [
        (Frequency.M1, timedelta(minutes=1)),
        (Frequency.M5, timedelta(minutes=5)),
        (Frequency.M15, timedelta(minutes=15)),
        (Frequency.H1, timedelta(hours=1)),
        (Frequency.D1, timedelta(days=1)),
        (Frequency.W1, timedelta(days=7)),
    ],
)
def test_supported_frequencies_uniform_utc_bar_open(
    freq: Frequency, expected_delta: timedelta
) -> None:
    res = SyntheticMarketDataProvider().generate_ohlcv(_make_request(frequency=freq, n_bars=4))
    assert [b.source_row_number for b in res.raw_bars] == [1, 2, 3, 4]
    expected_ts = [
        (UTC_START + i * expected_delta).isoformat().replace("+00:00", "Z") for i in range(4)
    ]
    assert [b.source_timestamp for b in res.raw_bars] == expected_ts
    assert res.source_timezone == "UTC"
    assert res.bar_label_convention == BarLabelConvention.OPEN
    assert res.bar_convention_status == BarConventionStatus.CONFIRMED


def test_monthly_frequency_rejected_with_unsupported_frequency_error() -> None:
    with pytest.raises(UnsupportedFrequencyError) as exc_info:
        SyntheticMarketDataProvider().generate_ohlcv(_make_request(frequency=Frequency.MO1))
    assert exc_info.value.retryable is False


# ---------------------------------------------------------------------------
# 13.5 Classification, entitlement & capabilities
# ---------------------------------------------------------------------------


def test_classification_entitlement_and_capabilities() -> None:
    provider = SyntheticMarketDataProvider()
    assert isinstance(provider, BaseDataProvider)
    assert not isinstance(provider, HistoricalBarFetcher)
    assert provider.licence_status == LicenceStatus.NOT_REQUIRED

    caps = provider.describe_capabilities()
    assert caps.default_origin == DataOrigin.SYNTHETIC
    assert caps.licence_status == LicenceStatus.NOT_REQUIRED
    assert caps.supported_frequencies == SUPPORTED_SYNTHETIC_FREQUENCIES
    assert caps.supports_historical_fetch is False
    assert caps.supports_file_upload is False
    assert caps.supports_volume is False
    assert caps.declares_no_volume is True
    assert caps.requires_auth is False
    assert caps.requires_request_attestation is False
    assert caps.commercial_redistribution_permitted is False

    check_production_entitlement(
        provider_code=provider.provider_code,
        licence_status=provider.licence_status,
        availability=AvailabilityStatus.ENABLED,
        data_origin=DataOrigin.SYNTHETIC,
        temporal_class=TemporalClass.NOT_APPLICABLE,
        is_synthetic=True,
    )

    res = provider.generate_ohlcv(_make_request())
    assert res.data_origin == DataOrigin.SYNTHETIC
    assert res.temporal_class == TemporalClass.NOT_APPLICABLE
    assert res.is_synthetic is True
    assert res.declares_no_volume is True
    assert res.source_metadata["synthetic_notice"] == SYNTHETIC_NOTICE
    assert res.source_metadata["drift_convention"] == "arithmetic_annual"
    assert res.source_metadata["calendar_policy"] == CALENDAR_POLICY
    assert res.source_metadata["volume_policy"] == "omitted_declared_null"


# ---------------------------------------------------------------------------
# 13.6 Immutability & serialization
# ---------------------------------------------------------------------------


def test_immutability_and_json_safe_serialization() -> None:
    req = _make_request()
    with pytest.raises(ValidationError):
        req.seed = 99  # type: ignore[misc]

    res = SyntheticMarketDataProvider().generate_ohlcv(req)
    assert isinstance(res.source_metadata, MappingProxyType)
    assert isinstance(res.raw_bars[0].payload, MappingProxyType)
    with pytest.raises(TypeError):
        res.source_metadata["seed"] = 999  # type: ignore[index]

    plain = to_json_compatible(res.source_metadata)
    assert isinstance(plain, dict)
    canonical = serialize_canonical_json(res.source_metadata)
    assert '"rng_algorithm":"PCG64"' in canonical


# ---------------------------------------------------------------------------
# 13.7 Numerical overflow / underflow guard (no silent clipping)
# ---------------------------------------------------------------------------


def test_overflow_raises_malformed_response_without_clipping() -> None:
    # Extreme drift + small periods_per_year forces exp() overflow to inf
    with pytest.raises(MalformedResponseError) as exc_info:
        SyntheticMarketDataProvider().generate_ohlcv(
            _make_request(
                starting_price=1e200,
                mu_annual=10.0,
                sigma_annual=0.0,
                periods_per_year=0.01,
                n_bars=5,
            )
        )
    assert exc_info.value.retryable is False


def test_underflow_raises_malformed_response_without_clipping() -> None:
    # Extreme negative drift forces exp() underflow to 0.0
    with pytest.raises(MalformedResponseError) as exc_info:
        SyntheticMarketDataProvider().generate_ohlcv(
            _make_request(
                starting_price=1e-200,
                mu_annual=-10.0,
                sigma_annual=0.0,
                periods_per_year=0.01,
                n_bars=5,
            )
        )
    assert exc_info.value.retryable is False
