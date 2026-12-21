from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from quantlab.market_data.normalization.ohlcv import (
    TS_AWARE,
    TS_DATE_ONLY,
    TS_NAIVE,
    TS_NULL,
    TS_UNSUPPORTED,
    _classify_timestamp_element,
    validate_ohlcv,
)


def _row(ts="2025-01-01T00:00:00Z", open_=10.0, high=12.0, low=9.0, close=11.0, volume=100.0):
    return {
        "timestamp": ts,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
    }


def _assert_utc_datetime_dtype(series: pd.Series) -> None:
    assert isinstance(series.dtype, pd.DatetimeTZDtype)
    assert str(series.dtype.tz) == "UTC"


def test_valid_ohlcv():
    frame = pd.DataFrame([_row()])
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert len(result) == 1
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_invalid_high():
    frame = pd.DataFrame([_row(open_=10, high=9, low=8, close=11)])
    with pytest.raises(ValueError, match="Inconsistent high"):
        validate_ohlcv(frame)


def test_invalid_low():
    frame = pd.DataFrame([_row(open_=10, high=12, low=11, close=10)])
    with pytest.raises(ValueError, match="Inconsistent low"):
        validate_ohlcv(frame)


def test_valid_ascending_historical_data_reindexed():
    frame = pd.DataFrame(
        [
            _row(ts="2025-01-01T00:00:00Z", open_=100, high=102, low=99, close=101, volume=0),
            _row(ts="2025-01-02T00:00:00Z", open_=101, high=104, low=100, close=103, volume=250),
            _row(ts="2025-01-03T00:00:00Z", open_=102, high=105, low=101, close=104, volume=500),
        ],
        index=[10, 20, 30],
    )
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert list(result.index) == [0, 1, 2]
    assert list(result["close"]) == [101, 103, 104]
    assert result["timestamp"].is_monotonic_increasing


def test_out_of_order_timestamps_rejected():
    """Canonical contract §3.6: out-of-order observations must not be silently re-sorted."""
    frame = pd.DataFrame(
        [
            _row(ts="2025-01-03T00:00:00Z", close=104),
            _row(ts="2025-01-01T00:00:00Z", close=101),
            _row(ts="2025-01-02T00:00:00Z", close=103),
        ]
    )
    with pytest.raises(ValueError, match="Out-of-order timestamps"):
        validate_ohlcv(frame)


@pytest.mark.parametrize("unit", ["s", "ms", "us", "ns"])
def test_timestamp_resolutions_preserved_as_utc(unit):
    """Independent-audit Finding TZ-3: the resolution unit itself must be asserted, not
    only tz-awareness — this is empirically confirmed, not merely documented, to be
    preserved exactly (no normalization to a different unit) across every pandas-3
    supported resolution, via the aware-input path (pre-existing UTC-aware column)."""
    ts = pd.Series(pd.to_datetime(["2025-01-01T00:00:00Z"])).dt.as_unit(unit)
    frame = pd.DataFrame(
        {
            "timestamp": ts,
            "open": [10.0],
            "high": [12.0],
            "low": [9.0],
            "close": [11.0],
            "volume": [100.0],
        }
    )
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].dtype.unit == unit, (
        f"expected resolution {unit!r} preserved, got {result['timestamp'].dtype.unit!r}"
    )
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


@pytest.mark.parametrize("unit", ["s", "ms", "us", "ns"])
def test_timestamp_resolutions_preserved_through_naive_localization_path(unit):
    """Same resolution-preservation guarantee, independently confirmed for the naive
    input + source_timezone localization path (not only the already-aware path above).
    05:00 Asia/Karachi (UTC+5, no DST) independently computed as 00:00 UTC."""
    ts = pd.Series(pd.to_datetime(["2025-01-01T05:00:00"])).dt.as_unit(unit)
    frame = pd.DataFrame(
        {
            "timestamp": ts,
            "open": [10.0],
            "high": [12.0],
            "low": [9.0],
            "close": [11.0],
            "volume": [100.0],
        }
    )
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].dtype.unit == unit, (
        f"expected resolution {unit!r} preserved, got {result['timestamp'].dtype.unit!r}"
    )
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_timestamp_python_datetimes_and_offsets_normalized_to_utc():
    pkt = timezone(timedelta(hours=5))
    frame = pd.DataFrame(
        [
            _row(ts=datetime(2025, 1, 1, 5, 0, 0, tzinfo=pkt)),
            _row(ts=datetime(2025, 1, 2, 0, 0, 0, tzinfo=timezone.utc)),
        ]
    )
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")
    assert result["timestamp"].iloc[1] == pd.Timestamp("2025-01-02T00:00:00Z")


def test_naive_timestamp_without_source_timezone_rejected():
    """Step 1.6 timezone correction: a naive timestamp is never silently assumed UTC.

    This is the regression test for the confirmed defect: the previous implementation
    called ``pd.to_datetime(..., utc=True)`` unconditionally, which silently treated
    every naive timestamp as UTC regardless of its actual source. That is wrong for
    PSX (``Asia/Karachi``, UTC+5) and must be rejected, not guessed.
    """
    frame = pd.DataFrame([_row(ts=datetime(2025, 1, 1, 12, 30, 0))])
    with pytest.raises(ValueError, match="require an explicit source_timezone"):
        validate_ohlcv(frame)


def test_naive_psx_timestamp_localized_to_correct_utc_instant():
    """Asia/Karachi is UTC+5 year-round (no DST) — 05:00 local is 00:00 UTC."""
    frame = pd.DataFrame([_row(ts=datetime(2025, 1, 1, 5, 0, 0))])
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_naive_timestamp_with_explicit_utc_source_timezone_accepted():
    frame = pd.DataFrame([_row(ts=datetime(2025, 1, 1, 12, 30, 0))])
    result = validate_ohlcv(frame, source_timezone="UTC")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T12:30:00Z")


def test_timezone_aware_timestamp_ignores_conflicting_source_timezone():
    """An already-aware instant's meaning is authoritative and is never reinterpreted,
    even if a (deliberately wrong) source_timezone is also supplied."""
    frame = pd.DataFrame([_row(ts="2025-01-01T00:00:00Z")])
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_invalid_source_timezone_identifier_rejected():
    frame = pd.DataFrame([_row(ts=datetime(2025, 1, 1, 12, 30, 0))])
    with pytest.raises(ValueError, match="Invalid source_timezone"):
        validate_ohlcv(frame, source_timezone="Not/AZone")


def test_nonexistent_local_time_at_dst_spring_forward_rejected():
    """2025-03-09 02:30 does not exist in America/New_York (clocks jump 02:00->03:00)."""
    frame = pd.DataFrame([_row(ts=datetime(2025, 3, 9, 2, 30, 0))])
    with pytest.raises(ValueError, match="ambiguous or nonexistent"):
        validate_ohlcv(frame, source_timezone="America/New_York")


def test_ambiguous_local_time_at_dst_fall_back_rejected():
    """2025-11-02 01:30 occurs twice in America/New_York (clocks fall back 02:00->01:00)."""
    frame = pd.DataFrame([_row(ts=datetime(2025, 11, 2, 1, 30, 0))])
    with pytest.raises(ValueError, match="ambiguous or nonexistent"):
        validate_ohlcv(frame, source_timezone="America/New_York")


def test_naive_out_of_order_timestamps_rejected_after_localization():
    """The out-of-order check still applies to the new naive+source_timezone path,
    not only to already-aware input."""
    frame = pd.DataFrame(
        [
            _row(ts=datetime(2025, 1, 3, 5, 0, 0), close=104),
            _row(ts=datetime(2025, 1, 1, 5, 0, 0), close=101),
            _row(ts=datetime(2025, 1, 2, 5, 0, 0), close=103),
        ]
    )
    with pytest.raises(ValueError, match="Out-of-order timestamps"):
        validate_ohlcv(frame, source_timezone="Asia/Karachi")


def test_mixed_naive_and_aware_timestamps_in_one_dataset_rejected():
    """Mixing a naive and an already-aware representation in one column is rejected
    outright rather than guessed at — there is no safe way to apply one
    source_timezone to only some of the rows."""
    frame = pd.DataFrame(
        [
            _row(ts="2025-01-01T00:00:00Z"),
            _row(ts=datetime(2025, 1, 2, 5, 0, 0)),
        ]
    )
    with pytest.raises(ValueError, match="Cannot mix timezone-aware and naive"):
        validate_ohlcv(frame, source_timezone="Asia/Karachi")


# --- Adversarial numpy.datetime64 coverage (independent audit Finding TZ-1) ---------
#
# Prior to this fix, `_element_is_aware` had no branch for raw `numpy.datetime64`
# scalars, which fall through to its final `return None` ("unknown") rather than being
# recognized as naive. When such a value shared an object-dtype column with at least
# one value the detector *did* recognize as timezone-aware, the column was classified
# `is_aware=True`, and the hidden `np.datetime64` value was silently reinterpreted as
# already-UTC via `pd.to_datetime(..., utc=True)` — reproducing, for this one
# representation, the exact "naive silently assumed UTC" defect this whole correction
# was meant to eliminate. These tests independently compute every expected UTC instant
# by hand; none is derived by calling `validate_ohlcv` and reading back its own output.


def test_raw_numpy_datetime64_without_source_timezone_rejected():
    """A bare np.datetime64 is naive (it has no timezone concept at all) and must be
    rejected exactly like a naive Python datetime, not silently assumed UTC."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([np.datetime64("2025-01-01T12:30:00")], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="require an explicit source_timezone"):
        validate_ohlcv(frame)


def test_raw_numpy_datetime64_localized_to_correct_utc_instant():
    """05:00 Asia/Karachi (UTC+5, no DST) independently computed as 00:00 UTC."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([np.datetime64("2025-01-01T05:00:00")], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_aware_datetime_mixed_with_raw_numpy_datetime64_rejected():
    """The adversarial input from independent-audit Finding TZ-1: one detected-aware
    value sharing a column with one raw np.datetime64 must still be rejected as a
    mixed naive/aware dataset, not silently treated as all-UTC."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [
                    datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
                    np.datetime64("2025-01-02T05:00:00"),
                ],
                dtype=object,
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    with pytest.raises(ValueError, match="Cannot mix timezone-aware and naive"):
        validate_ohlcv(frame, source_timezone="Asia/Karachi")


def test_raw_numpy_datetime64_mixed_with_naive_python_datetime_localized_correctly():
    """Two naive representations (np.datetime64 and Python datetime) in one column —
    neither is aware, so this is not a rejected mix; both localize under one explicit
    source_timezone. 05:00 and 06:00 Asia/Karachi (UTC+5) independently computed as
    00:00 and 01:00 UTC respectively."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [np.datetime64("2025-01-01T05:00:00"), datetime(2025, 1, 1, 6, 0, 0)],
                dtype=object,
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")
    assert result["timestamp"].iloc[1] == pd.Timestamp("2025-01-01T01:00:00Z")


def test_numpy_datetime64_nat_rejected():
    """np.datetime64('NaT') must be rejected as a missing timestamp, not silently
    treated as aware, naive-but-valid, or UTC."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([np.datetime64("NaT", "ns")], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Missing or invalid timestamps"):
        validate_ohlcv(frame)


def test_pandas_timestamp_and_python_datetime_still_behave_correctly_after_tz1_fix():
    """Regression guard: the np.datetime64 fix must not disturb pre-existing, already
    correct handling of pandas Timestamp and Python datetime objects."""
    pkt = timezone(timedelta(hours=5))
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [pd.Timestamp("2025-01-01T00:00:00Z"), datetime(2025, 1, 2, 5, 0, 0, tzinfo=pkt)],
                dtype=object,
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")
    assert result["timestamp"].iloc[1] == pd.Timestamp("2025-01-02T00:00:00Z")


def test_aware_data_with_invalid_source_timezone_still_rejected_eagerly():
    """Resolves independent-audit Finding TZ-2: source_timezone is validated eagerly
    even when the data turns out to be fully aware and the zone is never applied to
    localize anything — documented fail-fast behavior, locked in by this test."""
    frame = pd.DataFrame([_row(ts="2025-01-01T00:00:00Z")])
    with pytest.raises(ValueError, match="Invalid source_timezone"):
        validate_ohlcv(frame, source_timezone="Not/AZone")


# --- Structural fail-closed classification coverage (independent re-verification's
# Finding TZ-5: a bare datetime.date bypassed _element_is_aware exactly as
# numpy.datetime64 did before the TZ-1 fix, because that design's default for an
# unrecognized type was "unknown" rather than "rejected"). The replacement
# (_classify_timestamp_element) has no such default: every value is placed into one of
# five named categories, and an unrecognized representation is always TS_UNSUPPORTED,
# never silently treated as aware. These tests independently compute every expected
# UTC instant by hand; none is derived from validate_ohlcv's own output.


def test_bare_date_mixed_with_aware_datetime_rejected():
    """The exact TZ-5 adversarial input: a bare date must never silently ride along as
    UTC when it shares a column with a detected-aware value."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc), date(2025, 1, 2)],
                dtype=object,
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(frame)


def test_bare_date_alone_rejected_without_source_timezone():
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([date(2025, 1, 1)], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(frame)


def test_bare_date_never_silently_becomes_utc_midnight_even_with_source_timezone():
    """This is the critical date-only semantics guarantee: unlike a naive datetime or
    numpy.datetime64, supplying source_timezone does NOT make a bare date acceptable —
    there is no single convention (session open? close? exchange midnight?) that
    source_timezone alone could correctly establish for a daily bar's date label."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([date(2025, 1, 1), date(2025, 1, 2)], dtype=object),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(frame, source_timezone="Asia/Karachi")


def test_datetime_remains_distinguishable_from_bare_date():
    """Regression guard for the inheritance pitfall the remediation was warned about:
    datetime.datetime IS a subclass of datetime.date, so a full timestamp must never be
    misclassified as date-only, and a bare date must never be misclassified as a full
    (midnight) timestamp."""
    aware_frame = pd.DataFrame([_row(ts=datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc))])
    result = validate_ohlcv(aware_frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")

    date_frame = pd.DataFrame(
        {
            "timestamp": pd.Series([date(2025, 1, 1)], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(date_frame)


@pytest.mark.parametrize("bad_value", [1735776000000000000, object(), b"2025-01-01", 3.14])
def test_unsupported_timestamp_types_rejected_with_useful_error(bad_value):
    """Any representation outside the explicit allow-list — including a raw epoch
    integer, which this function intentionally no longer accepts now that unsupported
    types are rejected rather than silently parsed by accident — is rejected with an
    error naming the offending value and its type, not silently processed."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([bad_value], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Unsupported or unparseable timestamp value"):
        validate_ohlcv(frame)


def test_unsupported_type_mixed_with_aware_value_rejected():
    """An unsupported type must not be able to hide behind a detected-aware value
    either — the unsupported check runs unconditionally, before any aware/naive
    determination."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc), object()], dtype=object
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    with pytest.raises(ValueError, match="Unsupported or unparseable timestamp value"):
        validate_ohlcv(frame)


def test_four_aware_representations_str_datetime_timestamp_unify_and_detect_duplicate():
    """str, Python datetime, and pandas Timestamp — three distinct aware
    representations of the exact same instant — must unify deterministically and still
    be caught as duplicates. 05:00 Asia/Karachi-offset (+05:00) and the Z string both
    independently compute to the same 00:00 UTC instant."""
    pkt = timezone(timedelta(hours=5))
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                [
                    "2025-01-01T00:00:00Z",
                    datetime(2025, 1, 1, 5, 0, 0, tzinfo=pkt),
                    pd.Timestamp("2025-01-01T00:00:00+00:00"),
                ],
                dtype=object,
            ),
            "open": [10.0] * 3, "high": [12.0] * 3, "low": [9.0] * 3,
            "close": [11.0] * 3, "volume": [100.0] * 3,
        }
    )
    with pytest.raises(ValueError, match="Duplicate timestamps"):
        validate_ohlcv(frame)


def test_aware_representations_plus_naive_numpy_datetime64_rejected_deterministically():
    """Adding one naive numpy.datetime64 into an otherwise-aware mix of str/datetime
    representations must still be deterministically rejected, not silently absorbed."""
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series(
                ["2025-01-01T00:00:00Z", np.datetime64("2025-01-02T00:00:00")], dtype=object
            ),
            "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
            "close": [11.0, 11.0], "volume": [100.0, 100.0],
        }
    )
    with pytest.raises(ValueError, match="Cannot mix timezone-aware and naive"):
        validate_ohlcv(frame)


def test_null_and_nat_values_remain_rejected_after_structural_change():
    """Null/NaT handling must be unaffected by the classifier rewrite."""
    for bad_ts in (None, pd.NaT, np.nan, np.datetime64("NaT", "ns")):
        frame = pd.DataFrame(
            {
                "timestamp": pd.Series([bad_ts], dtype=object),
                "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
            }
        )
        with pytest.raises(ValueError, match="Missing or invalid timestamps"):
            validate_ohlcv(frame)


@pytest.mark.parametrize("null_volume", [None, np.nan, pd.NA])
def test_nullable_volume_accepted(null_volume):
    """Canonical contract §1: volume is nullable (e.g., venue-less OTC spot gold)."""
    frame = pd.DataFrame([_row(volume=null_volume)])
    result = validate_ohlcv(frame)
    assert len(result) == 1
    assert pd.isna(result["volume"].iloc[0])


def test_missing_required_columns_rejected():
    frame = pd.DataFrame([{"timestamp": "2025-01-01T00:00:00Z", "open": 10.0}])
    with pytest.raises(ValueError, match="Missing OHLCV columns"):
        validate_ohlcv(frame)


def test_empty_dataset_rejected():
    frame = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
    with pytest.raises(ValueError, match="Empty OHLCV dataset"):
        validate_ohlcv(frame)


def test_all_nan_ohlc_row_rejected_regression():
    """Regression test for Step 0.1 audit defect: all-NaN OHLC row must be rejected."""
    frame = pd.DataFrame(
        [
            _row(ts="2025-01-01T00:00:00Z"),
            _row(
                ts="2025-01-02T00:00:00Z",
                open_=np.nan,
                high=np.nan,
                low=np.nan,
                close=np.nan,
                volume=np.nan,
            ),
        ]
    )
    with pytest.raises(ValueError, match="Missing OHLC prices"):
        validate_ohlcv(frame)


@pytest.mark.parametrize("field", ["open", "high", "low", "close"])
def test_missing_ohlc_price_rejected(field):
    row = _row()
    row[field] = np.nan
    with pytest.raises(ValueError, match="Missing OHLC prices"):
        validate_ohlcv(pd.DataFrame([row]))


@pytest.mark.parametrize("bad_ts", [None, pd.NaT, np.nan])
def test_missing_timestamp_rejected(bad_ts):
    frame = pd.DataFrame([_row(ts=bad_ts)])
    with pytest.raises(ValueError, match="Missing or invalid timestamps"):
        validate_ohlcv(frame)


def test_invalid_timestamp_string_rejected():
    frame = pd.DataFrame([_row(ts="not-a-timestamp")])
    with pytest.raises(ValueError):
        validate_ohlcv(frame)


@pytest.mark.parametrize("bad_val", [np.inf, -np.inf])
def test_non_finite_ohlc_values_rejected(bad_val):
    frame = pd.DataFrame([_row(high=bad_val)])
    with pytest.raises(ValueError, match="Non-finite OHLC values"):
        validate_ohlcv(frame)


@pytest.mark.parametrize("bad_vol", [np.inf, -np.inf])
def test_infinite_volume_rejected(bad_vol):
    frame = pd.DataFrame([_row(volume=bad_vol)])
    with pytest.raises(ValueError, match="Non-finite volume values"):
        validate_ohlcv(frame)


def test_non_numeric_price_and_volume_strings_rejected():
    with pytest.raises(ValueError):
        validate_ohlcv(pd.DataFrame([_row(close="bad")]))
    with pytest.raises(ValueError):
        validate_ohlcv(pd.DataFrame([_row(volume="not-a-number")]))


def test_non_positive_price_and_negative_volume_rejected():
    with pytest.raises(ValueError, match="Invalid non-positive price"):
        validate_ohlcv(pd.DataFrame([_row(open_=0.0, low=0.0)]))
    with pytest.raises(ValueError, match="Invalid negative volume"):
        validate_ohlcv(pd.DataFrame([_row(volume=-1.0)]))


@pytest.mark.parametrize(
    "field,val",
    [
        ("open", 10 + 1j),
        ("high", 12 + 0j),
        ("volume", 100 + 2j),
    ],
)
def test_complex_values_rejected(field, val):
    row = _row()
    row[field] = val
    with pytest.raises(ValueError, match="Complex values are not permitted"):
        validate_ohlcv(pd.DataFrame([row]))


def test_complex_dtype_column_rejected():
    frame = pd.DataFrame(
        {
            "timestamp": ["2025-01-01T00:00:00Z"],
            "open": np.array([10.0 + 0.0j], dtype=np.complex128),
            "high": [12.0],
            "low": [9.0],
            "close": [11.0],
            "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Complex values are not permitted"):
        validate_ohlcv(frame)


def test_duplicate_timestamps_rejected_including_timezone_equivalents():
    pkt = timezone(timedelta(hours=5))
    frame = pd.DataFrame(
        [
            _row(ts="2025-01-01T00:00:00Z"),
            _row(ts=datetime(2025, 1, 1, 5, 0, 0, tzinfo=pkt)),
        ]
    )
    with pytest.raises(ValueError, match="Duplicate timestamps"):
        validate_ohlcv(frame)


# --- Finding TZ-7: resolution-aware numpy.datetime64 classification ----------------
#
# _classify_timestamp_element previously treated every numpy.datetime64 as TS_NAIVE
# regardless of resolution. A day-or-coarser-resolution value (e.g.
# numpy.datetime64("2025-01-15"), dtype datetime64[D]) carries no time-of-day at all —
# semantically identical to a bare datetime.date — and was silently given an invented
# midnight when source_timezone was supplied, exactly the harm the TZ-5 date-only rule
# exists to prevent. The classifier now inspects the value's resolution via
# np.datetime_data and routes Y/M/W/D to TS_DATE_ONLY, h-through-as to TS_NAIVE, and
# any unrecognized unit to TS_UNSUPPORTED (never defaulted to TS_NAIVE).
#
# These tests call _classify_timestamp_element directly (asserting the exact category,
# not merely whether validate_ohlcv raises) as well as validate_ohlcv end-to-end.


@pytest.mark.parametrize("unit", ["Y", "M", "W", "D"])
def test_classify_coarse_resolution_numpy_datetime64_as_date_only(unit):
    value = np.datetime64("2025-01-15", unit)
    assert _classify_timestamp_element(value) == TS_DATE_ONLY


@pytest.mark.parametrize("unit", ["h", "m", "s", "ms", "us", "ns", "ps", "fs", "as"])
def test_classify_time_bearing_resolution_numpy_datetime64_as_naive(unit):
    value = np.datetime64("2025-01-15T05:00:00", unit)
    assert _classify_timestamp_element(value) == TS_NAIVE


@pytest.mark.parametrize("unit", ["D", "h", "ns", "Y"])
def test_classify_numpy_nat_as_null_at_representative_resolutions(unit):
    value = np.datetime64("NaT", unit)
    assert _classify_timestamp_element(value) == TS_NULL


def test_classify_plain_numpy_nat_no_explicit_unit_as_null():
    assert _classify_timestamp_element(np.datetime64("NaT")) == TS_NULL


@pytest.mark.parametrize("bad_value", [object(), 1735776000000000000, b"2025-01-01", 3.14, False])
def test_classify_unsupported_input_types(bad_value):
    assert _classify_timestamp_element(bad_value) == TS_UNSUPPORTED


def test_classify_none_and_pd_nat_as_null():
    assert _classify_timestamp_element(None) == TS_NULL
    assert _classify_timestamp_element(pd.NaT) == TS_NULL
    assert _classify_timestamp_element(np.nan) == TS_NULL


def test_classify_datetime_date_inheritance_distinguished_correctly():
    """datetime.datetime is a subclass of datetime.date — the classifier must check
    datetime first, or every full timestamp would be misclassified as date-only."""
    assert _classify_timestamp_element(datetime(2025, 1, 1, 5, 0, 0)) == TS_NAIVE
    assert _classify_timestamp_element(
        datetime(2025, 1, 1, 5, 0, 0, tzinfo=timezone.utc)
    ) == TS_AWARE
    assert _classify_timestamp_element(date(2025, 1, 1)) == TS_DATE_ONLY


def test_classify_pandas_timestamp_aware_and_naive():
    assert _classify_timestamp_element(pd.Timestamp("2025-01-01T00:00:00Z")) == TS_AWARE
    assert _classify_timestamp_element(pd.Timestamp("2025-01-01T00:00:00")) == TS_NAIVE


@pytest.mark.parametrize("unit", ["Y", "M", "W", "D"])
def test_day_or_coarser_numpy_datetime64_rejected_without_source_timezone(unit):
    value = np.datetime64("2025-01-15", unit)
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([value], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(frame)


@pytest.mark.parametrize("unit", ["Y", "M", "W", "D"])
def test_day_or_coarser_numpy_datetime64_rejected_even_with_source_timezone(unit):
    """The exact TZ-7 adversarial input: this must never silently invent a midnight."""
    value = np.datetime64("2025-01-15", unit)
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([value], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    with pytest.raises(ValueError, match="Bare date-only values"):
        validate_ohlcv(frame, source_timezone="Asia/Karachi")


@pytest.mark.parametrize("unit", ["h", "m", "s", "ms", "us", "ns"])
def test_hour_and_finer_numpy_datetime64_remains_valid_with_source_timezone(unit):
    """05:00 Asia/Karachi (UTC+5, no DST) independently computed as 00:00 UTC."""
    value = np.datetime64("2025-01-01T05:00:00", unit)
    assert value.dtype == np.dtype(f"datetime64[{unit}]")  # confirm the fixture retains the intended resolution
    frame = pd.DataFrame(
        {
            "timestamp": pd.Series([value], dtype=object),
            "open": [10.0], "high": [12.0], "low": [9.0], "close": [11.0], "volume": [100.0],
        }
    )
    result = validate_ohlcv(frame, source_timezone="Asia/Karachi")
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T00:00:00Z")


def test_existing_aware_timestamp_and_daily_bar_behavior_unaffected_by_tz7_fix():
    """Regression guard: a legitimate full aware daily-bar timestamp (e.g. a
    provider-specific session-close convention) must remain unaffected."""
    frame = pd.DataFrame(
        [
            {"timestamp": "2025-01-01T17:00:00+05:00", "open": 100.0, "high": 102.0,
             "low": 99.0, "close": 101.0, "volume": 500.0},
            {"timestamp": "2025-01-02T17:00:00+05:00", "open": 101.0, "high": 103.0,
             "low": 100.0, "close": 102.0, "volume": 600.0},
        ]
    )
    result = validate_ohlcv(frame)
    _assert_utc_datetime_dtype(result["timestamp"])
    assert result["timestamp"].iloc[0] == pd.Timestamp("2025-01-01T12:00:00Z")
    assert result["timestamp"].iloc[1] == pd.Timestamp("2025-01-02T12:00:00Z")
    assert result["timestamp"].is_monotonic_increasing
