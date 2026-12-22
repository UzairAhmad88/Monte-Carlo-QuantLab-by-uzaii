# Phase 2, Step 2.5 — Decimal & Numeric Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Exact `Decimal` Conversion Policy
- Parse directly from raw `str` (or `int`/`Decimal`) via `decimal.Decimal` — **never** route numeric strings through binary `float()`.
- Reject `bool`, `complex`, `""`, whitespace-only, `"NaN"`, `"sNaN"`, `"Infinity"`, `"-Infinity"`, non-numeric strings, and invalid exponents.
- Preserve exact decimal meaning; **never** silently round or truncate prices.
- Canonical negative-zero (`Decimal("-0")`, `Decimal("-0.00")`) normalized to `Decimal("0")` **for volume only** (negative/zero prices are always invalid!).
- Leading/trailing zeros do not alter `Decimal` numeric value.

## 2. Proposed Precision & Range Bounds (Pending Owner Approval)
| Guard | Proposed Default | Rationale |
|---|---|---|
| `max_numeric_string_length` | `64` chars | Blocks pathological DoS numeric strings |
| `max_significant_digits` | `28` digits | Matches Python stdlib `Decimal` default precision |
| `max_scale` (fractional digits) | `18` digits | Supports crypto satoshi/wei-style fractional prices |
| `min_exponent` / `max_exponent` | `-18` / `+18` | Prevents `Decimal` context exhaustion / overflow |

*(No silent rounding; values exceeding bounds fail with `INVALID_NUMERIC` / `DECIMAL_OVERFLOW` quality issue.)*

## 3. Instrument Precision & Tick-Size Semantics
Separate three distinct concepts:
1. Mathematically valid positive finite `Decimal` price.
2. Precision alignment (`price` decimal places `<= instrument.price_precision`).
3. Tick-size alignment (`(price % instrument.tick_size) == 0`).
- **Recommended default (pending owner confirmation):** Precision and tick-size mismatches produce **`MEDIUM` / `LOW` warning issues** (never silent rounding, never automatic dataset rejection unless owner chooses stricter policy).

## 4. `VolumeStatus` Mapping
| Input Case | `volume` | `volume_status` | Quality Outcome |
|---|---|---|---|
| Positive numeric (`"12500"`) | `Decimal("12500")` | `PRESENT` | Valid |
| Explicit zero (`"0"`, `"-0"`) | `Decimal("0")` | `ZERO` | Valid (`LOW`/`MEDIUM` note if non-holiday equity) |
| Omitted column + `declares_no_volume=True` (`None`) | `None` | `DECLARED_NULL` | Valid (e.g., synthetic, OTC gold) |
| Present column, empty cell (`""`) | `None` | `MISSING_UPSTREAM` | `MEDIUM` / `HIGH` issue (never filled with `0`) |
| Invalid (`"abc"`, `"-1"`, `"NaN"`, `"Inf"`) | *(unparseable)* | *(not assigned)* | `CRITICAL` issue (row rejected; never converted to `0`/`None`) |
