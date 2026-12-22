"""Exact Decimal numeric parsing & VolumeStatus classification (Step 2.5.1).

Strictly avoids binary ``float`` intermediaries for financial numeric strings.
Preserves exact decimal representation without silent rounding or truncation.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, Overflow
import re

from quantlab.schemas import VolumeStatus

MAX_NUMERIC_STRING_LENGTH = 64
MAX_SIGNIFICANT_DIGITS = 28
MAX_SCALE = 18
MIN_EXPONENT = -18
MAX_EXPONENT = 18

_STRICT_DECIMAL_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


@dataclass(frozen=True)
class DecimalParseResult:
    """Outcome of parsing a raw financial numeric cell."""

    value: Decimal | None
    error_code: str | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class VolumeParseResult:
    """Outcome of parsing a raw volume cell alongside ``VolumeStatus``."""

    value: Decimal | None
    volume_status: VolumeStatus | None
    error_code: str | None = None
    error_message: str | None = None


def _count_significant_digits(dec: Decimal) -> int:
    tup = dec.as_tuple()
    digits = tup.digits
    if not digits:
        return 0
    # Strip leading zeros; keep trailing zeros as part of explicit precision.
    idx = 0
    while idx < len(digits) and digits[idx] == 0:
        idx += 1
    if idx == len(digits):
        return 1  # zero itself has 1 significant digit
    return len(digits) - idx


def parse_exact_decimal(raw: object) -> DecimalParseResult:
    """Parse a raw value directly into a bounded finite ``Decimal``.

    Rejects ``bool``, ``complex``, binary ``float`` (to prevent hidden rounding
    artifacts in financial pipelines), blank strings, ``NaN``, ``sNaN``,
    ``Infinity``, malformed syntax, and values exceeding approved bounds.
    """
    if raw is None:
        return DecimalParseResult(None, "MISSING_VALUE", "Value is None.")
    if isinstance(raw, (bool, complex, float)):
        return DecimalParseResult(
            None,
            "INVALID_NUMERIC",
            f"Unsupported numeric type {type(raw).__name__}; supply exact str, int, or Decimal.",
        )

    if isinstance(raw, int):
        text = str(raw)
        if len(text) > MAX_NUMERIC_STRING_LENGTH:
            return DecimalParseResult(
                None,
                "DECIMAL_OVERFLOW",
                f"Integer exceeds max_numeric_string_length ({MAX_NUMERIC_STRING_LENGTH}).",
            )
        dec = Decimal(raw)
    elif isinstance(raw, Decimal):
        dec = raw
        if len(str(raw)) > MAX_NUMERIC_STRING_LENGTH:
            return DecimalParseResult(
                None,
                "DECIMAL_OVERFLOW",
                f"Decimal exceeds max_numeric_string_length ({MAX_NUMERIC_STRING_LENGTH}).",
            )
    elif isinstance(raw, str):
        if len(raw) > MAX_NUMERIC_STRING_LENGTH:
            return DecimalParseResult(
                None,
                "DECIMAL_OVERFLOW",
                f"Numeric string exceeds max_numeric_string_length ({MAX_NUMERIC_STRING_LENGTH}).",
            )
        stripped = raw.strip()
        if not stripped:
            return DecimalParseResult(None, "MISSING_VALUE", "Numeric string is empty or blank.")
        if not _STRICT_DECIMAL_RE.fullmatch(stripped):
            return DecimalParseResult(
                None,
                "INVALID_NUMERIC",
                f"Malformed numeric string {raw!r}.",
            )
        try:
            # Decimal() preserves ALL input digits without context rounding so
            # significant-digit checks below reject >28 digits instead of rounding.
            dec = Decimal(stripped)
        except (InvalidOperation, Overflow, ValueError) as exc:
            return DecimalParseResult(
                None,
                "DECIMAL_OVERFLOW",
                f"Decimal conversion failed for {raw!r}: {exc}",
            )
    else:
        return DecimalParseResult(
            None,
            "INVALID_NUMERIC",
            f"Unsupported value type {type(raw).__name__}.",
        )

    if not dec.is_finite():
        return DecimalParseResult(None, "INVALID_NUMERIC", "Non-finite Decimal value rejected.")

    tup = dec.as_tuple()
    assert isinstance(tup.exponent, int)
    if tup.exponent < MIN_EXPONENT or tup.exponent > MAX_EXPONENT:
        return DecimalParseResult(
            None,
            "DECIMAL_OVERFLOW",
            f"Decimal exponent {tup.exponent} outside allowed range [{MIN_EXPONENT}, {MAX_EXPONENT}].",
        )

    sig_digits = _count_significant_digits(dec)
    if sig_digits > MAX_SIGNIFICANT_DIGITS:
        return DecimalParseResult(
            None,
            "DECIMAL_OVERFLOW",
            f"Decimal significant digits ({sig_digits}) exceed limit ({MAX_SIGNIFICANT_DIGITS}).",
        )

    scale = -tup.exponent if tup.exponent < 0 else 0
    if scale > MAX_SCALE:
        return DecimalParseResult(
            None,
            "DECIMAL_OVERFLOW",
            f"Decimal scale ({scale}) exceeds limit ({MAX_SCALE}).",
        )

    return DecimalParseResult(dec)


def parse_price_decimal(raw: object) -> DecimalParseResult:
    """Parse a strictly positive, finite OHLC price ``Decimal``."""
    res = parse_exact_decimal(raw)
    if res.value is None:
        if res.error_code == "MISSING_VALUE":
            return DecimalParseResult(None, "MISSING_OHLC_PRICE", res.error_message)
        return res
    if res.value <= Decimal("0"):
        return DecimalParseResult(
            None,
            "NON_POSITIVE_PRICE",
            f"Price must be strictly positive (> 0), got {res.value}.",
        )
    return res


def parse_volume_decimal(
    raw: object,
    *,
    declares_no_volume: bool = False,
) -> VolumeParseResult:
    """Parse a nullable volume value preserving distinct ``VolumeStatus`` semantics."""
    if raw is None:
        if declares_no_volume:
            return VolumeParseResult(None, VolumeStatus.DECLARED_NULL)
        return VolumeParseResult(None, VolumeStatus.MISSING_UPSTREAM)

    if isinstance(raw, str) and not raw.strip():
        if declares_no_volume:
            return VolumeParseResult(None, VolumeStatus.DECLARED_NULL)
        return VolumeParseResult(None, VolumeStatus.MISSING_UPSTREAM)

    res = parse_exact_decimal(raw)
    if res.value is None:
        return VolumeParseResult(None, None, "INVALID_VOLUME", res.error_message)

    if res.value < Decimal("0"):
        return VolumeParseResult(
            None,
            None,
            "INVALID_VOLUME",
            f"Volume cannot be negative, got {res.value}.",
        )

    # Deterministic canonicalization of negative zero for volume only.
    if res.value == Decimal("0"):
        return VolumeParseResult(Decimal("0"), VolumeStatus.ZERO)

    return VolumeParseResult(res.value, VolumeStatus.PRESENT)


def format_canonical_decimal(value: Decimal) -> str:
    """Format a finite ``Decimal`` deterministically without scientific drift."""
    if not value.is_finite():
        raise ValueError("Cannot format non-finite Decimal.")
    if value == Decimal("0"):
        return "0"
    return format(value, "f")


def check_precision_and_tick(
    price: Decimal,
    *,
    price_precision: int | None = None,
    tick_size: Decimal | None = None,
) -> list[tuple[str, str]]:
    """Return non-mutating ``LOW`` diagnostic findings for precision/tick mismatches."""
    findings: list[tuple[str, str]] = []
    tup = price.as_tuple()
    assert isinstance(tup.exponent, int)
    actual_scale = -tup.exponent if tup.exponent < 0 else 0

    if price_precision is not None and actual_scale > price_precision:
        findings.append(
            (
                "PRECISION_MISMATCH",
                f"Price scale ({actual_scale}) exceeds instrument price_precision ({price_precision}).",
            )
        )

    if tick_size is not None:
        if not tick_size.is_finite() or tick_size <= Decimal("0"):
            findings.append(
                (
                    "TICK_SIZE_MISMATCH",
                    f"Instrument tick_size {tick_size!r} is invalid; cannot verify alignment.",
                )
            )
        else:
            try:
                remainder = price % tick_size
                if remainder != Decimal("0"):
                    findings.append(
                        (
                            "TICK_SIZE_MISMATCH",
                            f"Price {price} is not an exact multiple of tick_size {tick_size}.",
                        )
                    )
            except (InvalidOperation, Overflow):
                findings.append(
                    (
                        "TICK_SIZE_MISMATCH",
                        f"Could not evaluate tick_size alignment for price {price}.",
                    )
                )

    return findings
