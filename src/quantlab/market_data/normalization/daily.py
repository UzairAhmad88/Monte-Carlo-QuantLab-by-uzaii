"""Separate daily date-only normalization path (Step 2.5.3).

Keeps Phase 1 ``quantlab.market_data.normalization.ohlcv.validate_ohlcv()``
strictly unchanged (bare dates remain rejected there). This module handles
explicit ``frequency="1d"`` date-only bars without ever fabricating UTC
midnight or inventing an exchange calendar.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quantlab.market_data.normalization.timestamps import _localize_strict
from quantlab.market_data.providers.errors import UnsupportedFrequencyError
from quantlab.schemas import BarConventionStatus, BarLabelConvention, Frequency


@dataclass(frozen=True)
class DailyBarTimestampResult:
    """Normalized daily date-only bar timestamp outcome."""

    session_date: date | None
    ts_utc: datetime | None
    bar_label_convention: BarLabelConvention
    bar_convention_status: BarConventionStatus
    error_code: str | None = None
    error_message: str | None = None


def normalize_daily_date_only_bar(
    raw_date: str,
    *,
    frequency: Frequency,
    source_timezone: str | None,
    bar_label_convention: BarLabelConvention,
    calendar_id: str | None = None,
    session_open_time: time | None = None,
    session_close_time: time | None = None,
) -> DailyBarTimestampResult:
    """Interpret one ``YYYY-MM-DD`` daily bar date strictly under explicit metadata.

    - Requires ``frequency == Frequency.D1`` (raises ``UnsupportedFrequencyError`` otherwise).
    - Preserves ``session_date`` even when ``ts_utc`` cannot be derived safely.
    - When ``bar_label_convention == UNCONFIRMED``, ``source_timezone`` is ``None``,
      or the explicit session open/close time is not supplied, returns ``ts_utc=None``
      and ``bar_convention_status=UNCONFIRMED`` (never invents midnight UTC).
    - Does NOT require ``calendar_id`` when no exchange-session instant is fabricated.
    """
    if frequency != Frequency.D1:
        raise UnsupportedFrequencyError(
            f"Daily date-only normalization requires frequency='1d', got {frequency.value!r}."
        )

    try:
        session_date = date.fromisoformat(raw_date.strip())
    except ValueError as exc:
        return DailyBarTimestampResult(
            session_date=None,
            ts_utc=None,
            bar_label_convention=bar_label_convention,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="INVALID_TIMESTAMP",
            error_message=f"Invalid daily date string {raw_date!r}: {exc}",
        )

    if bar_label_convention == BarLabelConvention.UNCONFIRMED:
        return DailyBarTimestampResult(
            session_date=session_date,
            ts_utc=None,
            bar_label_convention=BarLabelConvention.UNCONFIRMED,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="UNCONFIRMED_DAILY_CONVENTION",
            error_message="Daily bar_label_convention is unconfirmed; ts_utc left NULL.",
        )

    if source_timezone is None:
        return DailyBarTimestampResult(
            session_date=session_date,
            ts_utc=None,
            bar_label_convention=bar_label_convention,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="MISSING_SOURCE_TIMEZONE",
            error_message="Daily date-only bar requires explicit source_timezone to compute ts_utc.",
        )

    target_time = (
        session_open_time if bar_label_convention == BarLabelConvention.OPEN else session_close_time
    )
    if target_time is None:
        return DailyBarTimestampResult(
            session_date=session_date,
            ts_utc=None,
            bar_label_convention=bar_label_convention,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="UNCONFIRMED_DAILY_CONVENTION",
            error_message=(
                f"Explicit session_{bar_label_convention.value}_time is required to derive ts_utc "
                f"(calendar_id={calendar_id!r}); never fabricating midnight UTC."
            ),
        )

    try:
        tz = ZoneInfo(source_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return DailyBarTimestampResult(
            session_date=session_date,
            ts_utc=None,
            bar_label_convention=bar_label_convention,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="INVALID_TIMESTAMP",
            error_message=f"Invalid IANA source_timezone: {source_timezone!r}.",
        )

    naive_dt = datetime.combine(session_date, target_time)
    utc_dt, dst_err = _localize_strict(naive_dt, tz)
    if dst_err is not None or utc_dt is None:
        return DailyBarTimestampResult(
            session_date=session_date,
            ts_utc=None,
            bar_label_convention=bar_label_convention,
            bar_convention_status=BarConventionStatus.UNCONFIRMED,
            error_code="DST_AMBIGUOUS_OR_NONEXISTENT",
            error_message=dst_err,
        )

    return DailyBarTimestampResult(
        session_date=session_date,
        ts_utc=utc_dt.astimezone(timezone.utc),
        bar_label_convention=bar_label_convention,
        bar_convention_status=BarConventionStatus.CONFIRMED,
    )
