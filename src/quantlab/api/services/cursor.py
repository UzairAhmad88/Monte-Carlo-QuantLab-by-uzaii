"""Deterministic lexicographic cursor encoding/decoding for Step 2.7 pagination.

Every opaque cursor embeds ``(scope_id, order_by, direction, filter_hash)`` plus
the last row's sort value and ``source_row_number`` tie-breaker so reusing a
cursor with different filters, ordering, direction, or dataset fails closed
with ``CursorValidationError`` (HTTP 422).
"""

import base64
import binascii
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any, Literal
from uuid import UUID

OrderByField = Literal["source_row", "ts_utc", "session_date"]
SortDirection = Literal["asc", "desc"]


class CursorValidationError(ValueError):
    """Raised when a pagination cursor is malformed or mismatched to query bindings."""


@dataclass(frozen=True)
class DecodedCursor:
    scope_id: str
    order_by: OrderByField
    direction: SortDirection
    filter_hash: str
    last_source_row_number: int
    last_ts_utc: datetime | None = None
    last_session_date: date | None = None


def compute_filter_hash(filters: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hex digest over normalized query filters."""
    canonical = json.dumps(filters, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def encode_cursor(
    *,
    scope_id: str | UUID,
    order_by: OrderByField,
    direction: SortDirection,
    filter_hash: str,
    last_source_row_number: int,
    last_ts_utc: datetime | None = None,
    last_session_date: date | None = None,
) -> str:
    """Encode pagination state as an opaque URL-safe base64 JSON token."""
    payload: dict[str, Any] = {
        "v": 1,
        "scope_id": str(scope_id),
        "order_by": order_by,
        "direction": direction,
        "filter_hash": filter_hash,
        "last_source_row_number": last_source_row_number,
    }
    if order_by == "ts_utc":
        if last_ts_utc is None:
            raise CursorValidationError("ts_utc cursor requires last_ts_utc.")
        payload["last_ts_utc"] = last_ts_utc.astimezone(UTC).isoformat()
    elif order_by == "session_date":
        if last_session_date is None:
            raise CursorValidationError("session_date cursor requires last_session_date.")
        payload["last_session_date"] = last_session_date.isoformat()

    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(
    token: str,
    *,
    expected_scope_id: str | UUID,
    expected_order_by: OrderByField,
    expected_direction: SortDirection,
    expected_filter_hash: str,
) -> DecodedCursor:
    """Decode and strictly verify cursor bindings against the active query."""
    if not token or not isinstance(token, str):
        raise CursorValidationError("Cursor must be a non-empty string.")
    padding = "=" * (-len(token) % 4)
    try:
        decoded_bytes = base64.urlsafe_b64decode((token + padding).encode("ascii"))
        payload = json.loads(decoded_bytes.decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise CursorValidationError("Malformed pagination cursor.") from exc

    if not isinstance(payload, dict) or payload.get("v") != 1:
        raise CursorValidationError("Unsupported pagination cursor format.")

    if payload.get("scope_id") != str(expected_scope_id):
        raise CursorValidationError("Cursor does not match requested resource.")
    if payload.get("order_by") != expected_order_by:
        raise CursorValidationError("Cursor order_by does not match active query.")
    if payload.get("direction") != expected_direction:
        raise CursorValidationError("Cursor direction does not match active query.")
    if payload.get("filter_hash") != expected_filter_hash:
        raise CursorValidationError("Cursor filters do not match active query.")

    row_num = payload.get("last_source_row_number")
    if isinstance(row_num, bool) or not isinstance(row_num, int) or row_num < 1:
        raise CursorValidationError("Cursor last_source_row_number must be an integer >= 1.")

    last_ts_utc: datetime | None = None
    last_session_date: date | None = None
    if expected_order_by == "ts_utc":
        raw_ts = payload.get("last_ts_utc")
        if not isinstance(raw_ts, str):
            raise CursorValidationError("Cursor missing last_ts_utc for ts_utc ordering.")
        try:
            parsed_ts = datetime.fromisoformat(raw_ts)
        except ValueError as exc:
            raise CursorValidationError("Cursor last_ts_utc is invalid ISO-8601.") from exc
        if parsed_ts.tzinfo is None or parsed_ts.utcoffset() is None:
            raise CursorValidationError("Cursor last_ts_utc must be timezone-aware UTC.")
        last_ts_utc = parsed_ts.astimezone(UTC)
    elif expected_order_by == "session_date":
        raw_date = payload.get("last_session_date")
        if not isinstance(raw_date, str):
            raise CursorValidationError("Cursor missing last_session_date for session_date ordering.")
        try:
            last_session_date = date.fromisoformat(raw_date)
        except ValueError as exc:
            raise CursorValidationError("Cursor last_session_date is invalid ISO date.") from exc

    return DecodedCursor(
        scope_id=str(expected_scope_id),
        order_by=expected_order_by,
        direction=expected_direction,
        filter_hash=expected_filter_hash,
        last_source_row_number=row_num,
        last_ts_utc=last_ts_utc,
        last_session_date=last_session_date,
    )
