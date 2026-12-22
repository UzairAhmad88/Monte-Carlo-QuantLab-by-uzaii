# Phase 2 — Data Quality & Normalization Specification (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — ADR-016 ACCEPTED (`2026-12-22`); BUILDS ON VERIFIED `src/quantlab/market_data/normalization/ohlcv.py`** |
| Revision | Correction round (2026-12-22) per independent architecture review |
| Companion docs | `docs/market-data/CANONICAL_DATA_MODEL.md`, `docs/market-data/DATA_QUALITY_SPECIFICATION.md` |

---

## 1. Two Distinct Normalization Paths (Preserving Strict Phase 1 `validate_ohlcv`)

1. **Existing Phase 1 `validate_ohlcv()` (`src/quantlab/market_data/normalization/ohlcv.py`):**
   - **MUST remain unchanged.** Bare date-only values (`datetime.date`, `np.datetime64[Y/M/W/D]`) remain unconditionally rejected here.
2. **Proposed Phase 2 `normalize_daily_date_only_bars()` (separate normalization-layer mechanism for ordinary daily CSVs):**
   - Requires **all four** explicit inputs:
     - `frequency == "1d"`
     - Explicit `calendar_id`
     - Explicit valid IANA `source_timezone`
     - Explicit `bar_label_convention` (`"open"` | `"close"` | `"unconfirmed"`)
   - Always preserves the exact raw date string as `source_timestamp` and stores `session_date` (`datetime.date`).
   - **When `bar_label_convention` is confirmed (`"open"` or `"close"`):** derives `ts_utc` deterministically from the calendar's documented session open/close time in `source_timezone`, converted to UTC.
   - **When `bar_label_convention == "unconfirmed"`:** **never invents a session open or close time.** Stores `ts_utc = NULL` with `session_date` and verbatim `source_timestamp` preserved for inspection, sets `bar_convention_status = "unconfirmed"`, and sets **`analytical_eligible = False`** so the dataset cannot silently enter calculations.

---

## 2. Timezone Correctness vs. Daily-Bar Eligibility Matrix

A timezone-aware timestamp establishes an exact **instant**, NOT the semantic boundary (`open`/`close`/interval/calendar) of an OHLC bar. For daily bars, distinguish: (a) timezone/offset correctness, (b) bar interval semantics, (c) bar-label convention, and (d) market-session calendar.

| Market / Source | `source_timezone` | Daily-Bar Convention | Confirmation Status | Analytical Eligibility |
|---|---|---|---|---|
| **PSX** (`PSO`, `HBL`, `OGDC`, `MEBL`) | `Asia/Karachi` (`UTC+5`, no DST) | Session open/close label | **Unconfirmed** (pending primary PSX confirmation) | **`False`** until confirmed |
| **Binance klines** (`BTCUSDT`, `ETHUSDT`) | `UTC` | UTC day open (`00:00:00Z`, **Binance-specific**) | **Confirmed for Binance klines only** | **`True`** (subject to `valid` status & ADR-008 licence) |
| **Other crypto CSV / providers** | Must be declared explicitly | Must be declared explicitly (**do NOT auto-apply Binance convention**) | **Unconfirmed** unless declared | **`False`** until bar semantics & calendar declared |
| **XAUUSD (OTC)** | Provider-specific (`17:00 America/New_York` placeholder; observes US DST) | Daily-close convention | **Unconfirmed** (`PROVIDER_RESEARCH.md §C`) | **`False`** until provider-specific convention confirmed |
| **User CSV (full tz-aware ts, daily)** | From offset/`Z` or explicit `source_timezone` | **Must be explicitly declared** (offset alone does NOT confirm OHLC bar semantics!) | Confirmed **only** if interval, label convention, & calendar are explicitly declared | **`True`** only when all 4 metadata items are confirmed; otherwise **`False`** (preserved for inspection) |
| **User CSV (date-only `1d`)** | Must be explicitly supplied | Must be explicitly declared (`open`/`close`/`unconfirmed`) | Mirrors declared status | **`True`** only if convention confirmed; **`False`** if `unconfirmed` (`ts_utc=NULL`) |
| **Synthetic** | Always `UTC` | Explicit UTC bar open/close | **Confirmed** | **`True`** (always tagged `is_synthetic=True`) |

---

## 3. Dataset Eligibility Separation

Every dataset exposes **three distinct access levels**:

1. **Inspection retrieval** (`GET /api/v1/datasets/{id}`, observations): permitted for `valid`, `quarantined`, and `unconfirmed` datasets (subject to ADR-008 licence check) so engineers/owners can diagnose issues.
2. **Quality-report retrieval** (`GET /api/v1/datasets/{id}/quality-report`): always permitted for auditability.
3. **Analytical consumption eligibility** (`analytical_eligible == True`): requires **ALL** of:
   - `data_status == "valid"` (no `CRITICAL` or `HIGH` issues)
   - `bar_convention_status == "confirmed"` (all `ts_utc` non-null)
   - Licence / availability cleared (ADR-008)
   - **Quarantined, rejected, and unconfirmed datasets MUST NEVER silently enter** simulations, portfolio calculations, or risk analytics.

---

## 4. Out-of-Order Ingestion Policy (`HIGH` → `quarantined`)

- `validate_ohlcv()` continues to raise `ValueError("Out-of-order timestamps")` — never silently re-sorts.
- The Phase 2 Ingestion/Validation Service records `DataQualityIssue(severity="HIGH", rule_code="OUT_OF_ORDER_TIMESTAMP")` and persists the dataset with `data_status="quarantined"`, `analytical_eligible=False`.

---

## 5. Nullable Volume Provenance Semantics

| Case | Raw Input | `volume` stored | `volume_status` | Valid? |
|---|---|---|---|---|
| Normal traded bar | `125000` | `125000` | `present` | Yes |
| Zero-volume bar | `0` | `0` | `zero` | Yes (`MEDIUM` flag if equity non-holiday) |
| Legitimately absent (adapter sets `declares_no_volume=True`) | `None` / empty cell | `NULL` | `declared_null` | Yes |
| Missing upstream (no declaration) | `None` / `NaN` / empty cell | `NULL` | `missing_upstream` | `MEDIUM`/`HIGH` issue |
| Invalid / malformed | `"abc"`, `-5`, `inf`, `10+1j` | *(not stored)* | *(rejected)* | **No — `CRITICAL`** |

---

## 6. FX Rate Normalization Rules (User-Uploaded FX CSV — Step 2.8)

- **Rate convention:** **`rate = units of quote_currency per 1 unit of base_currency`**.
- **Direct conversion:** `amount_in_quote = amount_in_base * rate`.
- **Inverse conversion:** Allowed **only** when caller explicitly passes `allow_invert=True`; computes `1 / rate` and sets `is_inverted=True` in provenance. Never silent.
- **Staleness policy:** `max_staleness_hours` is supplied at **query/policy time** (e.g., default `72h` weekday FX, `24h` crypto), NOT stored as an intrinsic property of the historical `FxRate` row.
- **Alignment:** Strict backward-only `as_of` matching (`rate.ts_utc <= requested_as_of_utc`). Zero look-ahead.
