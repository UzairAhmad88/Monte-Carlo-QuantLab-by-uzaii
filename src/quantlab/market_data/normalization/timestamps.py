"""Strict full-timestamp parsing & IANA localization (Step 2.5.2).

Never silently assumes UTC for naive timestamps and never guesses DST folds
or nonexistent local wall-clock times. Embedded offsets and ``Z`` are treated
strictly as observation-level timestamp information, never as ``source_timezone``
declarations.
"""

from dataclasses import dataclass
from datetime import date, datetime, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MAX_TIMESTAMP_STRING_LENGTH = 64
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class TimestampParseResult:
    """Outcome of interpreting a single verbatim ``source_timestamp``."""

    ts_utc: datetime | None
    session_date: date | None
    is_aware: bool = False
    is_date_only: bool = False
    error_code: str | None = None
    error_message: str | None = None


def _load_zone(source_timezone: str) -> ZoneInfo | None:
    try:
        return ZoneInfo(source_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return None


def _localize_strict(naive_dt: datetime, tz: ZoneInfo) -> tuple[datetime | None, str | None]:
    """Localize a naive wall-clock datetime, rejecting DST gaps and folds."""
    dt0 = naive_dt.replace(tzinfo=tz, fold=0)
    dt1 = naive_dt.replace(tzinfo=tz, fold=1)

    # Nonexistent local time (spring-forward gap): round-trip fails to match wall clock.
    rt0 = dt0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
    rt1 = dt1.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
    if rt0 != naive_dt or rt1 != naive_dt:
        return None, f"Nonexistent local time during DST transition: {naive_dt.isoformat()!r}."

    # Ambiguous local time (fall-back fold): fold=0 and fold=1 map to different UTC instants.
    if dt0.astimezone(timezone.utc) != dt1.astimezone(timezone.utc):
        return None, f"Ambiguous local time during DST transition: {naive_dt.isoformat()!r}."

    return dt0.astimezone(timezone.utc), None


def is_date_only_string(raw_timestamp: str) -> bool:
    """Return ``True`` when raw timestamp matches ``YYYY-MM-DD`` date-only form."""
    return bool(_DATE_ONLY_RE.fullmatch(raw_timestamp.strip()))


def parse_full_timestamp(
    raw_timestamp: str,
    *,
    source_timezone: str | None = None,
) -> TimestampParseResult:
    """Parse one verbatim timestamp string without mutating ``source_timestamp``.

    Date-only inputs return ``is_date_only=True`` with ``ts_utc=None`` so the
    caller routes them through ``quantlab.market_data.normalization.daily``
    rather than inventing midnight UTC.
    """
    if not isinstance(raw_timestamp, str):
        return TimestampParseResult(
            None, None, error_code="INVALID_TIMESTAMP", error_message="Timestamp must be a string."
        )
    if len(raw_timestamp) > MAX_TIMESTAMP_STRING_LENGTH:
        return TimestampParseResult(
            None,
            None,
            error_code="INVALID_TIMESTAMP",
            error_message=f"Timestamp exceeds max_timestamp_string_length ({MAX_TIMESTAMP_STRING_LENGTH}).",
        )

    stripped = raw_timestamp.strip()
    if not stripped:
        return TimestampParseResult(
            None, None, error_code="INVALID_TIMESTAMP", error_message="Timestamp is empty or blank."
        )

    if _DATE_ONLY_RE.fullmatch(stripped):
        try:
            parsed_date = date.fromisoformat(stripped)
        except ValueError as exc:
            return TimestampParseResult(
                None,
                None,
                is_date_only=True,
                error_code="INVALID_TIMESTAMP",
                error_message=f"Invalid calendar date {raw_timestamp!r}: {exc}",
            )
        return TimestampParseResult(ts_utc=None, session_date=parsed_date, is_date_only=True)

    iso_candidate = stripped[:-1] + "+00:00" if stripped.endswith(("Z", "z")) else stripped
    try:
        parsed = datetime.fromisoformat(iso_candidate)
    except (ValueError, OverflowError) as exc:
        return TimestampParseResult(
            None,
            None,
            error_code="INVALID_TIMESTAMP",
            error_message=f"Unparseable timestamp {raw_timestamp!r}: {exc}",
        )

    if parsed.tzinfo is not None and parsed.utcoffset() is not None:
        utc_dt = parsed.astimezone(timezone.utc)
        return TimestampParseResult(
            ts_utc=utc_dt,
            session_date=utc_dt.date(),
            is_aware=True,
        )

    # Naive timestamp: MUST have explicit valid IANA source_timezone.
    if source_timezone is None:
        return TimestampParseResult(
            None,
            parsed.date(),
            is_aware=False,
            error_code="MISSING_SOURCE_TIMEZONE",
            error_message=(
                f"Naive timestamp {raw_timestamp!r} requires an explicit source_timezone; "
                "naive timestamps are never silently assumed to be UTC."
            ),
        )

    tz = _load_zone(source_timezone)
    if tz is None:
        return TimestampParseResult(
            None,
            parsed.date(),
            is_aware=False,
            error_code="INVALID_TIMESTAMP",
            error_message=f"Invalid IANA source_timezone: {source_timezone!r}.",
        )

    utc_dt, dst_err = _localize_strict(parsed, tz)
    if dst_err is not None or utc_dt is None:
        return TimestampParseResult(
            None,
            parsed.date(),
            is_aware=False,
            error_code="DST_AMBIGUOUS_OR_NONEXISTENT",
            error_message=dst_err,
        )

    return TimestampParseResult(
        ts_utc=utc_dt,
        session_date=parsed.date(),
        is_aware=False,
    )
