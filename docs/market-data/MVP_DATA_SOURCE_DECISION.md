# MVP Data Source Decision

Recommendation for Phase 2 (`docs/MASTER_ROADMAP.md`), built on
`docs/market-data/PROVIDER_RESEARCH.md` and `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md`. **No
commercial approval is claimed for any source merely because it is technically accessible** — every
recommendation below states explicitly whether it is approved for development only, or requires further
confirmation before any external user sees it.

## 1. Readiness status by market (as required by this step)

| Market/Instrument(s) | Status | Basis |
|---|---|---|
| **BTCUSDT, ETHUSDT (Binance public klines)** | **DEVELOPMENT ONLY** | Technical access confirmed and well-documented (`PROVIDER_RESEARCH.md §A.1/§A.2`); commercial display/redistribution terms are **unconfirmed** (`§A.3`) — not "ready for production," not "blocked," specifically development-only until Binance's commercial terms are confirmed |
| **PSO, HBL, OGDC, MEBL (PSX, any direct source)** | **BLOCKED** (direct) / **REQUIRES COMMERCIAL APPROVAL** (via Twelve Data or CapitalStake) | PSX's own legal notice explicitly prohibits unlicensed commercial/derived-data use (`§B.2`); Twelve Data confirms technical coverage with a known price floor ($149/mo Venture) but redistribution/non-US-data approval is unconfirmed (`§B.6`); CapitalStake's sub-licensing terms are entirely unpublished (`§B.5`) |
| **XAUUSD via LBMA benchmark** | **BLOCKED** | Explicit IBA licence requirement confirmed independently in this research pass (`§C.1`); ADR-008 already excludes this path — reconfirmed, not newly decided |
| **XAUUSD via vendor OTC spot (Twelve Data or alternatives)** | **REQUIRES COMMERCIAL APPROVAL** | Same Twelve Data business-plan terms/price floor as PSX; alternatives (MetalCharts etc.) carry unverified-this-pass commercial terms |
| **Any FX pair, including PKR/USD** | **FUTURE SCOPE** | No source's commercial terms are confirmed (`§D`); not part of the v1 universe (ADR-006) regardless |
| **User-uploaded CSV/Parquet** | **READY FOR DEVELOPMENT** (and for MVP production use, per §6 below) | Not a vendor-licensing question; governed by the uploader's own rights attestation (`CANONICAL_DATA_MODEL.md §6`) |
| **Synthetic data** | **READY FOR DEVELOPMENT** (and for MVP production use) | No third-party rights involved; always labelled `synthetic` |

## 2. MVP data strategy recommendation

**Recommended for MVP (R0/R1, per `docs/product/MVP_SCOPE.md`)**: **CSV upload + synthetic generation +
Binance (development/internal use only)**, exactly as already proposed in ADR-008 and
`docs/product/MVP_SCOPE.md §2` — this research pass **confirms that recommendation was correct and does not
change it**, while adding evidence for *why* each piece is suitable or not:

- **CSV and synthetic**: suitable for MVP **production use by any user**, not merely development, because
  neither depends on an unresolved third-party licence (§1). This is the one correction worth flagging
  relative to a looser reading of "MVP data sources are all internal-only" — CSV/synthetic are genuinely
  production-ready today, commercially, not just technically.
- **Binance**: suitable for **development and internal/owner-only use now**; **not** recommended for display to
  any paying external subscriber until Binance's commercial-use terms are confirmed (§1), because this
  research pass could not confirm them despite two direct attempts (the Vision PDF and the general ToU pages
  both failed to yield readable clause text — `PROVIDER_RESEARCH.md §A.3`). This is a **stricter** position
  than assuming "a public, free, keyless API implies free commercial use," which the task's own instructions
  explicitly warn against assuming.
- **PSX, XAUUSD**: **not** part of the MVP data strategy at all, confirming `docs/product/MVP_SCOPE.md §2`'s
  existing design choice to defer licensed real data to V1. This research pass found the clearest, most
  concrete PSX commercial path (Twelve Data, Venture tier, $149/month, pending non-US-data approval
  confirmation) — this is new, useful evidence for the V1 budgeting conversation, but it does not change the
  MVP recommendation.

## 3. Initial supported instruments and intervals (MVP)

- **Instruments**: any user-uploaded instrument; platform-generated synthetic instruments; BTCUSDT and ETHUSDT
  via Binance, for internal/development display only (not shown to non-owner accounts).
- **Intervals**: **daily (`1d`) only** for MVP, consistent with `docs/REQUIREMENTS.md §1 FR-MD-05`'s scope.
  Binance's documented interval enum (`PROVIDER_RESEARCH.md §A.1`) supports finer frequencies for a future
  phase without a schema change (`CANONICAL_DATA_MODEL.md §7`), but nothing in the MVP scope requires them now.

## 4. Historical data strategy

- For Binance: fetch forward from each instrument's practical start date using the documented
  `startTime`/`endTime`/`limit=1000` mechanism (`PROVIDER_RESEARCH.md §A.1`), paging by advancing `startTime`
  past the last returned bar's close time — this exact paging approach is **not itself documented by Binance**
  and should be validated empirically (a small, non-destructive test fetch) before being relied on for bulk
  ingestion, rather than assumed correct from community convention alone.
- For CSV: the uploader supplies whatever historical range they have; no platform-side "backfill" exists for
  user data by definition.
- For synthetic: history is generated on demand for the requested range and seed; nothing is "backfilled."

## 5. Data freshness expectations (MVP)

- Binance (dev/internal only): daily bars refreshed once per UTC day after that day's close, since MVP uses
  `1d` frequency only; no real-time freshness expectation is set because MVP does not promise real-time data to
  any user.
- CSV/synthetic: freshness is meaningless in the live-data sense; the dataset's `retrieved_at`/creation
  timestamp is simply recorded (`CANONICAL_DATA_MODEL.md §1`).

## 6. Storage approach (MVP)

Canonical bars stored per `CANONICAL_DATA_MODEL.md §1` in PostgreSQL (per the already-accepted ADR-010), with
`provider_id = binance | user_upload | synthetic` as the only values needed at MVP scope — no PSX/XAUUSD rows
exist in the MVP database at all, which is a simpler and safer posture than storing licence-gated data and
relying purely on an `availability` flag to keep it hidden.

## 7. Fallback behavior (MVP)

If Binance is unavailable (rate-limited or down), the MVP's only user-facing fallback is: the affected
instrument's data workspace shows a clear "data temporarily unavailable" state (ties to
`docs/product/USER_WORKFLOWS.md` Workflow A's error states) — **never** a silent substitution of stale or
synthetic data presented as if it were live, which would violate the provenance/trust commitments in
`docs/product/PRODUCT_VISION.md §8`.

## 8. Development vs. production configuration (MVP)

A configuration flag (or, more robustly, the `availability` field on each instrument/provider pairing, per
`LICENSING_AND_COMMERCIAL_RIGHTS.md §3`) distinguishes "Binance data visible to the owner's own development/
testing accounts" from "Binance data visible to any other account." At MVP launch, **no account other than the
owner's own should see Binance-sourced data**, per §2's recommendation — this is a product/commercial
configuration decision for the owner to confirm, not merely an engineering toggle, and is flagged as the one
open decision in this document requiring explicit owner sign-off before Phase 2 implementation (§9).

## 9. Commercial approval conditions (summary)

| Before Binance data is shown to any non-owner account | Before PSX/XAUUSD is shown to any account |
|---|---|
| Binance's commercial/redistribution terms are confirmed in writing (not assumed from public-API accessibility) | A licence is signed (PSX: direct or via a confirmed vendor; XAUUSD: a vendor's business plan, confirmed to cover the intended use) |
| The owner explicitly approves treating Binance data as display-ready, given the confirmation above | `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1`'s row for that provider is updated from `UNKNOWN`/`No` to a recorded "Yes, per [licence reference]" |
