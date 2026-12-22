# Phase 2 — Provider Adapter Specification (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — ADR-008 & ADR-016 ACCEPTED (`2026-12-22`)** |
| Revision | Correction round (2026-12-22) per independent architecture review |
| Existing code | `src/quantlab/market_data/providers/base.py` (ABC only, 0 implementations) |

---

## 1. Architectural Boundary

- **Quant engine isolation:** `quantlab.engine` NEVER sees provider-native schemas, HTTP responses, or CSV structures.
- **Adapter ≠ Normalization ≠ Persistence:** Adapters return raw provider-native records + verbatim `source_timestamp` + declared timezone, `bar_label_convention`, `data_origin`, and `declares_no_volume` metadata.

---

## 2. Source Categories & Licensing Status (ADR-008 Accepted `2026-12-22`)

| Source | `data_origin` | `temporal_class` | `is_synthetic` | Licensing Status | Phase 2 Role |
|---|---|---|---|---|---|
| **User CSV Upload** | `user_csv` | **Explicitly required** (`historical` \| `delayed` \| `live`; never hardcoded) | `False` | User rights-attestation recorded (NOT a commercial redistribution licence) | **MVP source** (Step 2.3) |
| **Synthetic Generator** | `synthetic` | `not_applicable` | `True` (immutable) | Fully cleared | **MVP source** (Step 2.4) |
| **Binance public klines** | `provider_api` | `historical`/`delayed`/`live` | `False` | **Restricted — internal dev/test only** (written commercial confirmation pending) | Deferred/optional; **NOT commercially cleared** |
| **PSX / XAUUSD / FX vendors** | `licensed_vendor` | `historical`/`delayed`/`live` | `False` | **Unresolved — licensing pending** (no scraping; no LBMA without IBA licence) | Out of scope until signed |

---

## 3. Proposed Contract Extensions (`base.py`)

- **Request (`HistoricalOhlcvRequest`):** `provider_symbol: str`, `start: datetime` (UTC-aware), `end: datetime` (UTC-aware), `frequency: FrequencyEnum`, `max_rows: int | None = None`.
- **Response (`HistoricalOhlcvResponse`):** `raw_bars: list[dict[str, object]]`, `data_origin`, `temporal_class`, `is_synthetic`, `source_timezone: str | None`, `bar_label_convention: Literal["open", "close", "unconfirmed"]`, `bar_convention_status: Literal["confirmed", "unconfirmed"]`, `provider_request_metadata: dict[str, object]`, `capability_notes: list[str]`, `declares_no_volume: bool = False`.
- **Typed Error Hierarchy:** `AuthenticationError` (no retry), `InvalidRequestError` (no retry), `UnsupportedOperationError` (no retry), `DataUnavailableError` (empty, no retry), `RateLimitError` (retry w/ backoff), `TransientProviderError` (retry w/ backoff).

---

## 4. CSV Ingestion Design (Sibling Path — Step 2.3)

- **Size limit:** Configurable max (default **10 MB** / **100,000 rows**).
- **Encoding & delimiters:** UTF-8 (with optional UTF-8 BOM), comma default (semicolon/tab opt-in); reject binary files.
- **Header mapping:** Explicit user-supplied column mapping DTO (`timestamp`, `open`, `high`, `low`, `close`, optional `volume`).
- **Date-only CSV support:** Routed to Phase 2's separate `normalize_daily_date_only_bars()` (requiring `frequency="1d"`, `calendar_id`, `source_timezone`, `bar_label_convention`) while keeping Phase 1's strict `validate_ohlcv()` unchanged.
- **Rights attestation provenance:** Records `rights_attestation_scope`, `rights_attestation_actor`, `rights_attestation_at`, and `rights_attestation_note`. Explicitly **not** proof of commercial redistribution rights (ADR-008 preserved).
- **Idempotency:** SHA-256 content hash + `idempotency_key`.
- **Structural vs. quality errors:** Structural errors fail immediately (`400/413/422`); financial-data issues produce `ValidationResult` + `DataQualityIssue` records.

---

## 5. Synthetic Data Provider Design (Sibling Path — Step 2.4)

Kept strictly separate from the future Phase 3/4 multi-path simulation engine:
- **Immutable identity:** `data_origin="synthetic"`, `temporal_class="not_applicable"`, `is_synthetic=True`.
- **Mathematical conventions (Option A — GBM arithmetic drift, used consistently everywhere):**
  - **`mu_annual`** ($\mu_{\text{annual}}$): annualized GBM **arithmetic drift** in $dS/S = \mu_{\text{annual}}\,dt + \sigma_{\text{annual}}\,dW$.
  - **`sigma_annual`** ($\sigma_{\text{annual}}$): annualized volatility ($\sigma_{\text{annual}} \ge 0$).
  - **Time increment** ($\Delta t$): `1 / periods_per_year` (`periods_per_year > 0`, e.g., `252` equity trading days, `260` weekday OTC, `365` crypto 24×7).
  - **Step log-return equation:** $\ln(C_t / C_{t-1}) = (\mu_{\text{annual}} - \tfrac{1}{2}\sigma_{\text{annual}}^2)\Delta t + \sigma_{\text{annual}}\sqrt{\Delta t}\,Z_t$, $Z_t \sim \mathcal{N}(0, 1)$, with $O_t = C_{t-1}$.
  - **Wick distribution (positive-price-preserving):** $u_t = |W_{u,t}|$, $d_t = |W_{d,t}|$ with $W_{u,t}, W_{d,t} \stackrel{\text{i.i.d.}}{\sim} \mathcal{N}(0, (\text{wick\_vol\_ratio}\cdot\sigma_{\text{annual}}\sqrt{\Delta t})^2)$ (default `wick_vol_ratio = 0.25`, bounded `[0.0, 2.0]`). `high = max(O_t, C_t) * exp(u_t)` and `low = min(O_t, C_t) * exp(-d_t)` — guarantees `low > 0` strictly and valid OHLC invariants.
  - **Parameter bounds & numerical safety:** `starting_price > 0`, `0.0 <= sigma_annual <= 5.0`, `-10.0 <= mu_annual <= 10.0`, `1 <= n_bars <= 100_000`; reject any generated bar with overflow, underflow to `0`, or non-finite values (`np.isfinite` & `> 0` check before returning).
  - **Deterministic reproducibility:** Explicit integer `seed` driving `numpy.random.Generator(PCG64(seed))`; identical inputs + seed produce bit-identical bars.
- **Boundary compliance:** Uses `numpy` directly inside `quantlab.market_data` (preserving `.importlinter` `market_data_isolation` — no `market_data → engine` import).
