# Phase 2, Step 2.4 — OHLCV & Timestamp Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Approved Half-Normal Multiplicative Wick Model
For each bar $t = 1, \dots, n_{\text{bars}}$:
$$
s_w = \text{wick\_vol\_ratio} \cdot \sigma_{\text{annual}}\sqrt{\Delta t}
$$
$$
u_t = |W_{u,t}|,\quad d_t = |W_{d,t}|,
\qquad W_{u,t}, W_{d,t} \stackrel{\text{i.i.d.}}{\sim} \mathcal{N}(0, s_w^2)
$$
$$
H_t = \max(O_t, C_t)\cdot e^{u_t}, \qquad L_t = \min(O_t, C_t)\cdot e^{-d_t}
$$
- Default `wick_vol_ratio = 0.25`.
- Upper and lower wick draws are independent.
- Guarantees $L_t > 0$, $H_t \ge \max(O_t, C_t)$, and $L_t \le \min(O_t, C_t)$ (unless floating-point overflow/underflow occurs, which raises `MalformedResponseError`).
- Price strings are formatted deterministically via `repr(float(val))` (exact round-trip IEEE-754 decimal representation) inside `RawBarRecord.payload` alongside `source_timestamp`.

## 2. Synthetic Volume Policy
- **Default (recommended):** `include_volume=False` (`declares_no_volume=True`, `payload["volume"] = None`) — avoids inventing economically meaningless volume without a calibrated volume model.
- Optional future extension (outside Step 2.4 MVP unless owner requests): explicitly tagged `volume_model` if ever added later.

## 3. Deterministic Timestamp Generation (No Invented Exchange Calendar)
- `start_ts_utc` must be explicitly timezone-aware UTC (`+00:00`); naive timestamps rejected.
- Step interval derived strictly from explicit `Frequency`:
  - `1m` → `timedelta(minutes=1)`
  - `5m` → `timedelta(minutes=5)`
  - `15m` → `timedelta(minutes=15)`
  - `1h` → `timedelta(hours=1)`
  - `1d` → `timedelta(days=1)`
  - `1w` → `timedelta(weeks=1)`
  - `1mo` → **unsupported in Step 2.4 MVP** (raises `UnsupportedFrequencyError` — variable month length).
- **Important:** Uniform UTC stepping does **NOT** simulate PSX holidays, weekends, or OTC session breaks — explicitly recorded in `source_metadata["calendar_policy"] = "uniform_utc_no_exchange_calendar"`.
- `source_timestamp`: ISO-8601 UTC string ending in `"Z"` (e.g., `"2026-12-22T00:00:00Z"`).
- `source_timezone`: `"UTC"` (explicitly declared for synthetic UTC bars).
- `bar_label_convention`: explicitly supplied on request (`"open"` or `"close"`); `bar_convention_status = BarConventionStatus.CONFIRMED` only when caller explicitly declares `"open"` or `"close"`.
- Note: `Step 2.4` still outputs `RawBarRecord` (Stages 1–2); downstream Stage 3 normalization (`Step 2.5`) parses `source_timestamp` and price strings into canonical `OhlcvObservation`.
