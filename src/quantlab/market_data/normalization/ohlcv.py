from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
import pandas as pd

PRICE_COLS = ["open", "high", "low", "close"]
NUMERIC_COLS = [*PRICE_COLS, "volume"]
REQUIRED = ["timestamp", *NUMERIC_COLS]

# The exhaustive set of categories _classify_timestamp_element can return. Every
# `return` in that function names one of these explicitly — there is no implicit
# "else" path, and no category silently behaves like another one.
TS_AWARE = "aware"
TS_NAIVE = "naive"
TS_DATE_ONLY = "date_only"
TS_NULL = "null"
TS_UNSUPPORTED = "unsupported"

# numpy.datetime64 resolution units that carry no time-of-day at all (year, month, week,
# day) — semantically a bare date, exactly like datetime.date, regardless of the value's
# Python *type*. See _classify_timestamp_element and Finding TZ-7.
_NP_DATE_ONLY_UNITS = frozenset({"Y", "M", "W", "D"})
# Every other numpy.datetime64 resolution unit this project recognizes as carrying a real
# (even if coarse) time-of-day component.
_NP_TIME_BEARING_UNITS = frozenset({"h", "m", "s", "ms", "us", "ns", "ps", "fs", "as"})


def _has_complex_values(series: pd.Series) -> bool:
    """Return True if a series has a complex dtype or contains any complex element."""
    if pd.api.types.is_complex_dtype(series.dtype):
        return True
    if series.dtype == object:
        return any(isinstance(val, (complex, np.complexfloating)) for val in series)
    return False


def _classify_timestamp_element(value: object) -> str:
    """Fail-closed per-element timestamp classification, performed *before* any
    whole-column parse.

    This replaces an earlier, less safe design (``_element_is_aware``) that returned
    ``None`` — "unknown" — for any value it didn't explicitly recognize, and let an
    "unknown" value silently ride along as if it were already UTC whenever it shared a
    column with at least one recognized timezone-aware value. That design let a raw
    ``numpy.datetime64`` scalar, and separately a bare ``datetime.date``, each bypass
    the timezone contract in turn (two independent-audit findings: TZ-1, then TZ-5) —
    the same defect class recurring because the design's *default* for an unrecognized
    type was unsafe, not because either specific type was hard to special-case.

    This function has no such default. Every branch below returns one of exactly five
    named categories (``TS_AWARE``, ``TS_NAIVE``, ``TS_DATE_ONLY``, ``TS_NULL``,
    ``TS_UNSUPPORTED``) — there is no implicit fall-through that could behave like
    "aware" or "naive" by accident. Any representation this function does not
    explicitly recognize is ``TS_UNSUPPORTED``, which ``validate_ohlcv`` rejects
    outright rather than processing. Adding support for a new representation means
    adding a new explicit branch here, never relying on the default.

    A third independent-audit finding (TZ-7) showed that exhaustiveness over *types* is
    not the same as exhaustiveness over the *semantic content* one type can carry: every
    ``numpy.datetime64`` was classified identically regardless of resolution, so a
    day-or-coarser-resolution value (e.g. ``numpy.datetime64("2025-01-15")``, which is
    ``datetime64[D]`` — no time-of-day at all) was treated as an ordinary naive
    timestamp and silently given an invented midnight during localization, exactly the
    harm the date-only rule exists to prevent. This function now inspects a
    ``numpy.datetime64`` value's resolution unit (via ``np.datetime_data``, never by
    parsing a string) and classifies ``Y``/``M``/``W``/``D`` as ``TS_DATE_ONLY`` and
    every finer unit (``h`` through ``as``) as ``TS_NAIVE``; an unrecognized unit is
    ``TS_UNSUPPORTED``, never defaulted to ``TS_NAIVE``.

    Per-element inspection (rather than a single whole-column parse) is also required
    because pandas 3's ``pd.to_datetime`` refuses to parse a column that mixes distinct
    UTC offsets at all (raising "Mixed timezones detected...") *unless* ``utc=True`` is
    passed from the start — even when every individual value is already timezone-aware.
    """
    if value is None or value is pd.NaT:
        return TS_NULL
    try:
        if pd.isna(value):
            return TS_NULL
    except (TypeError, ValueError):
        pass
    # datetime.datetime must be checked before datetime.date: `datetime` is a subclass
    # of `date` (not the reverse), so a full timestamp would be misclassified as a bare
    # date if the `date` branch were checked first. pandas.Timestamp is itself a
    # datetime.datetime subclass, so this one branch also covers it.
    if isinstance(value, (datetime, pd.Timestamp)):
        return TS_AWARE if value.tzinfo is not None else TS_NAIVE
    if isinstance(value, date):
        # A bare date (year/month/day only) carries no time-of-day and no timezone at
        # all — it is not "naive" in the datetime sense, it is a fundamentally
        # different, incomplete representation that this generic normalizer must never
        # paper over by inventing a time-of-day. See validate_ohlcv's "Date-only
        # semantics" docstring section.
        return TS_DATE_ONLY
    if isinstance(value, np.datetime64):
        # numpy.datetime64 has no timezone concept at all (not even an implicit UTC).
        # A missing/NaT instance (at any resolution) was already handled above by the
        # pd.isna() check, so reaching this branch means a real instant — but "real
        # instant" is not one semantic category: a numpy.datetime64 at Y/M/W/D
        # resolution carries no time-of-day whatsoever, exactly like a bare
        # datetime.date (Finding TZ-7), and must be classified the same way — never
        # treated as an ordinary naive timestamp with an implicit midnight. Resolution
        # is read via np.datetime_data (the supported inspection mechanism), not by
        # parsing a string representation.
        unit, _count = np.datetime_data(value.dtype)
        if unit in _NP_DATE_ONLY_UNITS:
            return TS_DATE_ONLY
        if unit in _NP_TIME_BEARING_UNITS:
            return TS_NAIVE
        # An unrecognized resolution unit (e.g. a future numpy addition, or the
        # "generic" unit outside the NaT case already handled above) is never defaulted
        # to naive — fail closed, consistent with every other unrecognized
        # representation in this function.
        return TS_UNSUPPORTED
    if isinstance(value, str):
        try:
            parsed = pd.Timestamp(value)
        except (ValueError, TypeError):
            return TS_UNSUPPORTED
        return TS_AWARE if parsed.tzinfo is not None else TS_NAIVE
    return TS_UNSUPPORTED


def validate_ohlcv(frame: pd.DataFrame, *, source_timezone: str | None = None) -> pd.DataFrame:
    """Validate and normalize a canonical OHLCV DataFrame.

    Timestamp & timezone contract (`CANONICAL_DATA_MODEL.md §3.1, §3.6`) — **enforced
    here**, not merely documented, for the UTC-conversion/DST-safety portion of §3.1
    (see the "Scope boundary" paragraph below for what this function does *not* cover):
    - Every element of the ``timestamp`` column is classified by
      ``_classify_timestamp_element`` into exactly one of five named categories
      (``TS_AWARE``, ``TS_NAIVE``, ``TS_DATE_ONLY``, ``TS_NULL``, ``TS_UNSUPPORTED``)
      *before* any whole-column parse — a fail-closed design with no implicit default:
      a representation this function does not explicitly recognize is always
      ``TS_UNSUPPORTED`` and is rejected, never silently treated as aware or naive.
      (Per-element, pre-parse classification is also required because pandas 3's
      ``pd.to_datetime`` refuses to parse a column mixing distinct UTC offsets at all
      unless ``utc=True`` is passed up front, even when every value is individually
      aware.) This closes, structurally rather than type-by-type, the defect class
      found twice by independent audit: a raw ``numpy.datetime64`` (Finding TZ-1) and a
      bare ``datetime.date`` (Finding TZ-5) each, in turn, silently bypassed an earlier
      design that defaulted an unrecognized type to "unknown" rather than rejecting it.
    - **Timezone-aware input** (``TS_AWARE``: an ISO string with a ``Z``/offset suffix,
      or a Python ``datetime``/pandas ``Timestamp`` with ``tzinfo`` set): converted to
      UTC via ``tz_convert``. The represented instant is never changed — whatever UTC
      offset the value actually carries is what determines that instant; this is true
      independent of whatever ``source_timezone`` the caller also supplies.
      ``source_timezone`` is **only** used to localize *naive* timestamps; it is
      **never** applied to already-aware input, and an already-aware instant's meaning
      is never reinterpreted even if ``source_timezone`` names a conflicting zone.
      * ``source_timezone``, when supplied, is syntactically validated (a real IANA
        zone) **eagerly, before classification is even consulted** — including when the
        data turns out to be fully aware and the zone is therefore never applied to
        localize anything. This is a deliberate fail-fast choice: a caller's typo in
        ``source_timezone`` is surfaced immediately rather than only on some inputs.
    - **Naive input** (``TS_NAIVE``: a full date+time with no tzinfo — this includes a
      naive ``datetime``/``Timestamp``, a naive ISO string, and a ``numpy.datetime64``
      at ``h``/``m``/``s``/``ms``/``us``/``ns``/``ps``/``fs``/``as`` resolution, which
      has no timezone concept at all but does carry a real time-of-day): **rejected
      unless the caller passes an
      explicit, valid ``source_timezone``** (an IANA zone name, e.g. ``"Asia/Karachi"``
      for PSX, ``"UTC"`` for an adapter that has already confirmed its naive timestamps
      are UTC, or the still-to-be-confirmed convention for XAUUSD once known). Naive
      timestamps are **never** silently assumed to be UTC. When provided, the naive
      series is localized to ``source_timezone`` and then converted to UTC.
      * An invalid/unrecognized ``source_timezone`` identifier is rejected immediately.
      * Ambiguous or nonexistent local times at a DST transition are **rejected**, never
        silently resolved by guessing — this project implements no DST-disambiguation
        policy beyond "reject," which is itself the documented, explicit policy.
    - **Date-only input (`TS_DATE_ONLY`) — a bare `datetime.date`, *or* a
      `numpy.datetime64` at `Y`/`M`/`W`/`D` resolution (resolved via `np.datetime_data`,
      never by parsing a string) — with no time-of-day and no timezone — is *always
      rejected by this function*, unconditionally, even when `source_timezone` is
      supplied.** This is deliberate, not an oversight, and it applies identically
      regardless of which of the two representations carries the date: providing
      `source_timezone` alone does not establish the correct convention for turning a
      daily bar's date *label* into a specific UTC instant — that label might represent
      the session open, the session close, an exchange-local midnight, or another
      provider-specific convention entirely, and this generic normalizer must never
      invent one by assuming midnight, no matter which Python/numpy type the caller
      used to express "just a date." A provider-specific adapter must interpret the
      date correctly before this function ever sees it (see the "Scope boundary"
      paragraph below); PSX, crypto, and XAUUSD daily-bar date conventions must each be
      confirmed separately before an adapter can discharge that responsibility, and none
      is confirmed yet (`PROVIDER_RESEARCH.md §C`). A future, explicit
      date-to-timestamp convention parameter could change this, but no such parameter
      exists today, and this function does not assume one.
    - **Unsupported or unparseable values (`TS_UNSUPPORTED`)** — any value that is
      neither a recognized datetime-like object, a `numpy.datetime64`, a bare `date`,
      nor a string `pandas.Timestamp` can parse — are **rejected immediately** with an
      error naming the offending value and its type. This replaces what used to be a
      silent "unknown → let it ride along as aware" default.
    - **Mixed naive and aware values within one column are rejected outright** (`"Cannot
      mix timezone-aware and naive timestamps in one dataset"`) rather than guessed at —
      there is no safe, deterministic way to apply one ``source_timezone`` to only some
      rows of a column. The fail-closed classifier above means no representation can
      bypass this rejection by going undetected: an aware value sharing a column with
      *any* naive value (`numpy.datetime64` included) is always caught, and a date-only
      value sharing a column with anything else is rejected by the date-only rule
      before the mixed-aware/naive check even runs.
    - The pandas datetime64 resolution unit (e.g., ``us`` in pandas 3 or ``ns`` in
      pandas 2) is preserved without lossy downcasting, for both the aware and the
      localized-naive paths.
    - Missing/NaT, unparseable, duplicate (including timezone-equivalent instants), and
      out-of-order timestamps are rejected rather than silently re-sorted. The future
      Phase 2 ingestion service is responsible for capturing out-of-order violations as
      ``HIGH`` quality findings (``data_status = quarantined``).

    **Scope boundary (resolves the independent audit's Findings TZ-4 and TZ-6) — three
    distinct responsibilities, not one.** `CANONICAL_DATA_MODEL.md §3.1` and
    `DATA_QUALITY_SPECIFICATION.md` (Timestamp consistency) require a canonical record
    to retain `source_timestamp` — the provider's original timestamp or date label,
    timezone and all — *alongside* `ts_utc`, so a normalization bug is independently
    detectable later by re-deriving one from the other. `docs/architecture/
    MARKET_DATA_ARCHITECTURE.md §4` assigns that requirement across three layers, and
    this docstring previously collapsed them into one ("Phase 2 adapters") — corrected
    here:
    1. **This function** (`validate_ohlcv`) is the existing, narrow OHLCV
       timestamp/numeric normalizer: it converts an already-merged `timestamp` column to
       UTC and validates OHLC/volume. It receives no `source_timestamp` input and
       returns none — it is structurally unable to discharge the dual-timestamp
       requirement by itself, and that is a deliberate scope boundary, not an oversight.
    2. **The Normalization Service** (`MARKET_DATA_ARCHITECTURE.md` §2's sequence
       diagram, §4) is the architecturally-assigned owner of producing the full
       canonical bar schema — *"UTC ts, source_timestamp, quote_currency, ..."* — by
       combining this function's UTC conversion with the `source_timestamp` a provider
       adapter supplies. **This function is the current, partial implementation of
       that service** (confirmed by `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`,
       which identifies it as the one piece of normalization/validation code that
       exists); the service as a whole, including `source_timestamp` passthrough, is
       not yet built.
    3. **Provider adapters** (`MARKET_DATA_ARCHITECTURE.md` §4: *"An adapter returns
       what the provider actually said (preserving `source_timestamp` verbatim)"*) are
       responsible for preserving the provider's original timestamp or date label
       unchanged, and for supplying this function with a correctly-interpreted full
       timestamp (not a bare date) and the matching `source_timezone` — per each
       provider's own, separately-confirmed convention (PSX `Asia/Karachi`; crypto
       `UTC`; XAUUSD not yet confirmed).
    No code implementing the Normalization Service's `source_timestamp` passthrough, or
    any provider adapter, exists in this repository yet. This paragraph exists so all
    three responsibilities are explicit, correctly attributed, and not silently
    collapsed into one — not to claim any of them is discharged by this function alone,
    and not to imply Step 1.6 has built the missing service or any adapter.

    Numeric & nullable-volume contract (`CANONICAL_DATA_MODEL.md §1, §3.5`):
    - Empty datasets and missing required columns are rejected.
    - Complex-valued numeric inputs (e.g., ``complex128`` or Python ``complex``) are
      explicitly rejected so imaginary components are never silently discarded.
    - OHLC prices (``open``, ``high``, ``low``, ``close``) must be real numeric,
      non-null (no all-NaN or partial-NaN rows), finite, and strictly positive.
    - ``volume`` is nullable per the canonical model (e.g., venue-less OTC spot gold):
      explicit null values (``None``, ``np.nan``, ``pd.NA``) are permitted, while
      non-null volume must be real numeric, finite, and non-negative. Numeric parsing
      failures (e.g., ``"bad"``) raise ``ValueError`` rather than becoming null.
      *Limitation:* after pandas coerces values into a float/nullable column, this
      DataFrame interface alone cannot distinguish an adapter-declared null from an
      upstream ``NaN``; Phase 2 adapters should pass an explicit schema/flag where that
      distinction must be audited.
    - ``high >= max(open, close, low)`` and ``low <= min(open, close, high)``.
    """
    missing = set(REQUIRED) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")

    out = frame[REQUIRED].copy()
    if out.empty:
        raise ValueError("Empty OHLCV dataset")

    if source_timezone is not None:
        try:
            ZoneInfo(source_timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Invalid source_timezone identifier: {source_timezone!r}") from exc

    raw_values = out["timestamp"]
    kinds = [_classify_timestamp_element(value) for value in raw_values]

    unsupported = [v for v, k in zip(raw_values, kinds) if k == TS_UNSUPPORTED]
    if unsupported:
        bad = unsupported[0]
        raise ValueError(
            f"Unsupported or unparseable timestamp value {bad!r} "
            f"(type {type(bad).__name__}); this normalizer accepts a timezone-aware or "
            "naive datetime/Timestamp/numpy.datetime64, or a parseable ISO string "
            f"(found {len(unsupported)} such value(s))"
        )

    if TS_DATE_ONLY in kinds:
        raise ValueError(
            "Bare date-only values (datetime.date, or numpy.datetime64 at Y/M/W/D "
            "resolution — neither carries a time-of-day) are rejected: a daily bar's "
            "date label may represent a provider-specific session, closing time, or "
            "trading-day convention that source_timezone alone cannot establish, and "
            "this generic normalizer never invents a time-of-day by assuming midnight. "
            "The provider-specific adapter must interpret the date per its own "
            "documented convention (PSX, crypto, and XAUUSD daily-bar conventions must "
            "each be confirmed separately), preserve the original date label as "
            "source_timestamp, and supply this function with a full timestamp instead"
        )

    present = {k for k in kinds if k in (TS_AWARE, TS_NAIVE)}
    if present == {TS_AWARE, TS_NAIVE}:
        raise ValueError("Cannot mix timezone-aware and naive timestamps in one dataset")
    is_aware = TS_AWARE in present

    if is_aware:
        # At least one element is confirmed timezone-aware, and none is confirmed
        # naive: convert the whole column to UTC without reinterpreting any instant.
        # Parsing with utc=True (rather than parsing first and converting after) is
        # what lets pandas correctly unify a column that mixes several distinct UTC
        # offsets into one UTC-aware column — exactly as this function's predecessor
        # already did successfully before a timezone contract was enforced at all.
        out["timestamp"] = pd.to_datetime(raw_values, utc=True, errors="raise")
    else:
        # No element is confirmed aware (every element is naive, missing, or
        # unparseable) — safe to parse as a single, uniformly-naive-or-missing column.
        raw_ts = pd.to_datetime(raw_values, errors="raise")
        non_null_raw = raw_ts.dropna()
        if non_null_raw.empty:
            # Nothing to localize (e.g. an all-missing column) — fall through so the
            # isna() check below reports it as a missing-timestamp error, not a
            # timezone error.
            out["timestamp"] = raw_ts
        else:
            if source_timezone is None:
                raise ValueError(
                    "Naive timestamps require an explicit source_timezone (e.g. "
                    "'Asia/Karachi', 'UTC'); naive timestamps are never silently "
                    "assumed to be UTC"
                )
            try:
                localized = raw_ts.dt.tz_localize(
                    source_timezone, ambiguous="raise", nonexistent="raise"
                )
            except Exception as exc:
                raise ValueError(
                    "Could not localize naive timestamps using "
                    f"source_timezone={source_timezone!r} (ambiguous or nonexistent "
                    f"local time is rejected, not guessed): {exc}"
                ) from exc
            out["timestamp"] = localized.dt.tz_convert("UTC")

    if out["timestamp"].isna().any():
        raise ValueError("Missing or invalid timestamps")

    for col in NUMERIC_COLS:
        if _has_complex_values(out[col]):
            raise ValueError(f"Complex values are not permitted in column '{col}'")
        out[col] = pd.to_numeric(out[col], errors="raise")

    if out[PRICE_COLS].isna().any().any():
        raise ValueError("Missing OHLC prices")

    if not np.isfinite(out[PRICE_COLS].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite OHLC values")

    non_null_volume = out["volume"].dropna()
    if not non_null_volume.empty:
        vol_arr = non_null_volume.to_numpy(dtype=float)
        if not np.isfinite(vol_arr).all():
            raise ValueError("Non-finite volume values")
        if (vol_arr < 0).any():
            raise ValueError("Invalid negative volume")

    if out.timestamp.duplicated().any():
        raise ValueError("Duplicate timestamps")

    if not out["timestamp"].is_monotonic_increasing:
        raise ValueError("Out-of-order timestamps")

    if (out[PRICE_COLS] <= 0).any().any():
        raise ValueError("Invalid non-positive price")

    if (out.high < out[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Inconsistent high")

    if (out.low > out[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Inconsistent low")

    return out.reset_index(drop=True)
