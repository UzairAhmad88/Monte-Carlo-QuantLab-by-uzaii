"""Deterministic single-path synthetic OHLCV provider (Step 2.4).

Implements **Stage 1 (Acquisition) -> Stage 2 (Raw Ingestion)** of ADR-016:
- Implements ``BaseDataProvider`` only (NOT ``HistoricalBarFetcher``).
- Self-contained ``numpy`` routine inside ``quantlab.market_data`` — zero
  imports from ``quantlab.engine`` (respects ``.importlinter``
  ``market_data_isolation``).
- Single-path historical fixture synthesis only; multi-path Monte Carlo
  simulation remains exclusively in ``quantlab.engine``.
- **Classification (ADR-003 / ADR-008):** ``data_origin=SYNTHETIC``,
  ``temporal_class=NOT_APPLICABLE``, ``is_synthetic=True``,
  ``licence_status=NOT_REQUIRED`` (never ``CLEARED``).
- **Volume policy:** Synthetic volume is never invented (``volume=None``,
  ``declares_no_volume=True``).
- **Timestamp policy:** Uniform UTC **bar-open** stepping with explicit
  ``calendar_policy="uniform_utc_no_exchange_calendar"``. Does NOT model
  exchange holidays, weekends, or real market sessions.
- **RNG policy:** Isolated ``numpy.random.Generator(PCG64(seed))`` per call;
  zero global NumPy random state.
"""

from datetime import datetime, timedelta, timezone
import math
from typing import Any

import numpy as np
from numpy.random import Generator, PCG64
from pydantic import BaseModel, ConfigDict, Field, field_validator

from quantlab.market_data.providers.base import (
    BaseDataProvider,
    HistoricalOhlcvAcquisitionResult,
    ProviderCapabilities,
    RawBarRecord,
    SymbolMapping,
    check_production_entitlement,
)
from quantlab.market_data.providers.errors import (
    MalformedResponseError,
    UnsupportedFrequencyError,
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

MODEL_NAME = "gbm_half_normal_wick"
MODEL_VERSION = "1.0.0"
DRIFT_CONVENTION = "arithmetic_annual"
CALENDAR_POLICY = "uniform_utc_no_exchange_calendar"
VOLUME_POLICY = "omitted_declared_null"
WICK_MODEL = "independent_half_normal_multiplicative"
RNG_ALGORITHM = "PCG64"
SYNTHETIC_NOTICE = "SYNTHETIC DATA — NOT OBSERVED MARKET DATA"

DEFAULT_WICK_VOL_RATIO = 0.25
MIN_MU_ANNUAL = -10.0
MAX_MU_ANNUAL = 10.0
MIN_SIGMA_ANNUAL = 0.0
MAX_SIGMA_ANNUAL = 5.0
MIN_WICK_VOL_RATIO = 0.0
MAX_WICK_VOL_RATIO = 2.0
MAX_SYNTHETIC_BARS = 100_000
MIN_SEED = 0
MAX_SEED = 2**63 - 1

FREQUENCY_TIMEDELTAS: dict[Frequency, timedelta] = {
    Frequency.M1: timedelta(minutes=1),
    Frequency.M5: timedelta(minutes=5),
    Frequency.M15: timedelta(minutes=15),
    Frequency.H1: timedelta(hours=1),
    Frequency.D1: timedelta(days=1),
    Frequency.W1: timedelta(days=7),
}
SUPPORTED_SYNTHETIC_FREQUENCIES: frozenset[Frequency] = frozenset(FREQUENCY_TIMEDELTAS.keys())


def _require_finite_float(value: object, *, field_name: str) -> float:
    if isinstance(value, bool | complex) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a finite real number.")
    as_float = float(value)
    if not math.isfinite(as_float):
        raise ValueError(f"{field_name} must be finite (NaN/Infinity rejected).")
    return as_float


def _format_utc_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class SyntheticGenerationRequest(BaseModel):
    """Frozen validated request for single-path synthetic OHLCV generation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    mapping: SymbolMapping
    starting_price: float
    mu_annual: float
    sigma_annual: float
    periods_per_year: float
    n_bars: int = Field(ge=1, le=MAX_SYNTHETIC_BARS)
    frequency: Frequency
    seed: int
    start_ts_utc: datetime
    wick_vol_ratio: float = DEFAULT_WICK_VOL_RATIO
    calendar_policy: str = CALENDAR_POLICY
    generated_at: datetime | None = None

    @field_validator("starting_price", mode="before")
    @classmethod
    def check_starting_price(cls, value: object) -> float:
        val = _require_finite_float(value, field_name="starting_price")
        if val <= 0.0:
            raise ValueError("starting_price must be strictly positive (> 0).")
        return val

    @field_validator("mu_annual", mode="before")
    @classmethod
    def check_mu_annual(cls, value: object) -> float:
        val = _require_finite_float(value, field_name="mu_annual")
        if not (MIN_MU_ANNUAL <= val <= MAX_MU_ANNUAL):
            raise ValueError(
                f"mu_annual must be within [{MIN_MU_ANNUAL}, {MAX_MU_ANNUAL}], got {val}."
            )
        return val

    @field_validator("sigma_annual", mode="before")
    @classmethod
    def check_sigma_annual(cls, value: object) -> float:
        val = _require_finite_float(value, field_name="sigma_annual")
        if not (MIN_SIGMA_ANNUAL <= val <= MAX_SIGMA_ANNUAL):
            raise ValueError(
                f"sigma_annual must be within [{MIN_SIGMA_ANNUAL}, {MAX_SIGMA_ANNUAL}], got {val}."
            )
        return val

    @field_validator("periods_per_year", mode="before")
    @classmethod
    def check_periods_per_year(cls, value: object) -> float:
        val = _require_finite_float(value, field_name="periods_per_year")
        if val <= 0.0:
            raise ValueError("periods_per_year must be strictly positive (> 0).")
        return val

    @field_validator("wick_vol_ratio", mode="before")
    @classmethod
    def check_wick_vol_ratio(cls, value: object) -> float:
        val = _require_finite_float(value, field_name="wick_vol_ratio")
        if not (MIN_WICK_VOL_RATIO <= val <= MAX_WICK_VOL_RATIO):
            raise ValueError(
                f"wick_vol_ratio must be within [{MIN_WICK_VOL_RATIO}, {MAX_WICK_VOL_RATIO}], got {val}."
            )
        return val

    @field_validator("n_bars", mode="before")
    @classmethod
    def reject_bool_n_bars(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("n_bars must be an int, not bool.")
        return value

    @field_validator("seed", mode="before")
    @classmethod
    def check_seed(cls, value: object) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("seed must be an explicit integer (bool/float/str rejected).")
        if not (MIN_SEED <= value <= MAX_SEED):
            raise ValueError(f"seed must be within [{MIN_SEED}, {MAX_SEED}], got {value}.")
        return value

    @field_validator("start_ts_utc")
    @classmethod
    def check_start_ts_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("start_ts_utc must be timezone-aware (naive timestamps rejected).")
        return value.astimezone(timezone.utc)

    @field_validator("generated_at")
    @classmethod
    def check_generated_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("generated_at must be timezone-aware (naive timestamps rejected).")
        return value.astimezone(timezone.utc)

    @field_validator("calendar_policy")
    @classmethod
    def check_calendar_policy(cls, value: str) -> str:
        if value != CALENDAR_POLICY:
            raise ValueError(
                f"Only {CALENDAR_POLICY!r} is supported in Step 2.4 (no exchange calendars implemented)."
            )
        return value


def _generate_gbm_ohlc(
    *,
    starting_price: float,
    mu_annual: float,
    sigma_annual: float,
    periods_per_year: float,
    n_bars: int,
    wick_vol_ratio: float,
    rng: Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate a single-path arithmetic-drift GBM OHLC series.

    Discrete-time step equation (Option A):
        log(C_t / C_{t-1}) = (mu_annual - 0.5 * sigma_annual**2) * dt
                             + sigma_annual * sqrt(dt) * Z_t
    with O_1 = S_0, O_t = C_{t-1}, and independent half-normal multiplicative
    upper/lower wicks scaled by ``wick_vol_ratio * sigma_annual * sqrt(dt)``.
    """
    dt = 1.0 / periods_per_year
    sqrt_dt = math.sqrt(dt)
    step_drift = (mu_annual - 0.5 * sigma_annual * sigma_annual) * dt
    step_vol = sigma_annual * sqrt_dt

    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        if sigma_annual == 0.0:
            log_returns = np.full(n_bars, step_drift, dtype=np.float64)
            u = np.zeros(n_bars, dtype=np.float64)
            d = np.zeros(n_bars, dtype=np.float64)
        else:
            z = rng.standard_normal(n_bars)
            log_returns = step_drift + step_vol * z
            wick_std = wick_vol_ratio * step_vol
            if wick_std == 0.0:
                u = np.zeros(n_bars, dtype=np.float64)
                d = np.zeros(n_bars, dtype=np.float64)
            else:
                u = np.abs(rng.normal(0.0, wick_std, n_bars))
                d = np.abs(rng.normal(0.0, wick_std, n_bars))

        cum_log_returns = np.cumsum(log_returns)
        closes = starting_price * np.exp(cum_log_returns)
        opens = np.empty(n_bars, dtype=np.float64)
        opens[0] = starting_price
        if n_bars > 1:
            opens[1:] = closes[:-1]
        body_max = np.maximum(opens, closes)
        body_min = np.minimum(opens, closes)
        highs = body_max * np.exp(u)
        lows = body_min * np.exp(-d)

    for name, arr in (("open", opens), ("high", highs), ("low", lows), ("close", closes)):
        if not np.all(np.isfinite(arr)):
            raise MalformedResponseError(
                f"Synthetic GBM produced non-finite {name} values (overflow/invalid draw).",
                provider_code="synthetic_gbm",
            )
        if not np.all(arr > 0.0):
            raise MalformedResponseError(
                f"Synthetic GBM produced non-positive {name} values (underflow to zero).",
                provider_code="synthetic_gbm",
            )

    if not (
        np.all(lows <= np.minimum(opens, closes))
        and np.all(highs >= np.maximum(opens, closes))
        and np.all(lows <= highs)
    ):
        raise MalformedResponseError(
            "Synthetic GBM violated OHLC geometry invariants.",
            provider_code="synthetic_gbm",
        )

    return opens, highs, lows, closes


class SyntheticMarketDataProvider(BaseDataProvider):
    """Deterministic single-path synthetic OHLCV market-data provider (Step 2.4).

    Does NOT implement ``HistoricalBarFetcher`` because it synthesizes data
    from model parameters rather than fetching observed market history.
    """

    @property
    def provider_code(self) -> str:
        return "synthetic_gbm"

    @property
    def default_origin(self) -> DataOrigin:
        return DataOrigin.SYNTHETIC

    @property
    def licence_status(self) -> LicenceStatus:
        """``NOT_REQUIRED`` — never ``CLEARED`` (synthetic data has no real-market licence)."""
        return LicenceStatus.NOT_REQUIRED

    def describe_capabilities(self) -> ProviderCapabilities:
        """Report synthetic generation capabilities explicitly (not real market fetch)."""
        return ProviderCapabilities(
            provider_code=self.provider_code,
            default_origin=self.default_origin,
            licence_status=self.licence_status,
            supported_frequencies=SUPPORTED_SYNTHETIC_FREQUENCIES,
            supported_markets=frozenset(),
            supports_historical_fetch=False,
            supports_file_upload=False,
            supports_volume=False,
            declares_no_volume=True,
            requires_auth=False,
            max_rows_per_request=MAX_SYNTHETIC_BARS,
            requires_request_attestation=False,
            commercial_redistribution_permitted=False,
        )

    def generate_ohlcv(
        self, request: SyntheticGenerationRequest
    ) -> HistoricalOhlcvAcquisitionResult:
        """Generate one deterministic, explicitly labelled synthetic OHLCV series."""
        if not isinstance(request, SyntheticGenerationRequest):
            raise MalformedResponseError(
                "request must be a valid SyntheticGenerationRequest instance.",
                provider_code=self.provider_code,
            )

        if request.frequency not in FREQUENCY_TIMEDELTAS:
            raise UnsupportedFrequencyError(
                f"Frequency {request.frequency.value!r} is not supported by synthetic_gbm "
                "(supported: 1m, 5m, 15m, 1h, 1d, 1w).",
                provider_code=self.provider_code,
            )

        check_production_entitlement(
            provider_code=self.provider_code,
            licence_status=self.licence_status,
            availability=AvailabilityStatus.ENABLED,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
            is_synthetic=True,
        )

        # Isolated PCG64 RNG per call — zero global NumPy random state.
        rng = Generator(PCG64(request.seed))
        opens, highs, lows, closes = _generate_gbm_ohlc(
            starting_price=request.starting_price,
            mu_annual=request.mu_annual,
            sigma_annual=request.sigma_annual,
            periods_per_year=request.periods_per_year,
            n_bars=request.n_bars,
            wick_vol_ratio=request.wick_vol_ratio,
            rng=rng,
        )

        step = FREQUENCY_TIMEDELTAS[request.frequency]
        start_utc = request.start_ts_utc.astimezone(timezone.utc)
        generated_at = (
            datetime.now(timezone.utc)
            if request.generated_at is None
            else request.generated_at.astimezone(timezone.utc)
        )

        raw_bars = tuple(
            RawBarRecord(
                source_row_number=i + 1,
                source_timestamp=_format_utc_z(start_utc + i * step),
                payload={
                    "open": repr(float(opens[i])),
                    "high": repr(float(highs[i])),
                    "low": repr(float(lows[i])),
                    "close": repr(float(closes[i])),
                    "volume": None,
                },  # type: ignore[arg-type]
            )
            for i in range(request.n_bars)
        )

        source_metadata: dict[str, Any] = {
            "provider_code": self.provider_code,
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "drift_convention": DRIFT_CONVENTION,
            "starting_price": request.starting_price,
            "mu_annual": request.mu_annual,
            "sigma_annual": request.sigma_annual,
            "periods_per_year": request.periods_per_year,
            "n_bars": request.n_bars,
            "frequency": request.frequency.value,
            "start_ts_utc": _format_utc_z(start_utc),
            "bar_label_convention": BarLabelConvention.OPEN.value,
            "calendar_policy": CALENDAR_POLICY,
            "wick_model": WICK_MODEL,
            "wick_vol_ratio": request.wick_vol_ratio,
            "volume_policy": VOLUME_POLICY,
            "seed": request.seed,
            "rng_algorithm": RNG_ALGORITHM,
            "numpy_version": np.__version__,
            "generated_at": _format_utc_z(generated_at),
            "canonical_instrument_id": str(request.mapping.instrument_id),
            "canonical_symbol": request.mapping.canonical_symbol,
            "synthetic_notice": SYNTHETIC_NOTICE,
        }

        return HistoricalOhlcvAcquisitionResult(
            provider_code=self.provider_code,
            mapping=request.mapping,
            data_origin=DataOrigin.SYNTHETIC,
            temporal_class=TemporalClass.NOT_APPLICABLE,
            is_synthetic=True,
            frequency=request.frequency,
            retrieved_at=generated_at,
            source_timezone="UTC",
            bar_label_convention=BarLabelConvention.OPEN,
            bar_convention_status=BarConventionStatus.CONFIRMED,
            declares_no_volume=True,
            raw_bars=raw_bars,
            source_metadata=source_metadata,  # type: ignore[arg-type]
            capability_notes=(
                SYNTHETIC_NOTICE,
                "Uniform UTC bar-open timestamps; NOT real exchange trading sessions.",
                "Single-path fixture synthesis; multi-path Monte Carlo stays in quantlab.engine.",
            ),
        )
