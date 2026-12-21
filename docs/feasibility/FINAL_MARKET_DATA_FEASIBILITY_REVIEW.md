# Final Market-Data Feasibility Review

Re-examines Step 0.3's research (`docs/market-data/*`, 7 documents + audit) with the status classification
this step requires. **No paid service is approved and no licensing right is assumed anywhere in this
document** — every status below reflects evidence already gathered, not a new determination of rights.

## 1. Status by source

| Source | Status | Basis |
|---|---|---|
| User-uploaded CSV | **READY FOR DEVELOPMENT** (and for MVP production use — not merely development, since it depends on no third-party licence) | `docs/market-data/MVP_DATA_SOURCE_DECISION.md §1` |
| Synthetic data | **READY FOR DEVELOPMENT** (and MVP production use) | Same |
| Binance | **DEVELOPMENT/INTERNAL USE ONLY** | Commercial terms unconfirmed despite two direct attempts to read them (`PROVIDER_RESEARCH.md §A.3`) |
| PSX (any direct source) | **BLOCKED** | PSX's own legal notice explicitly prohibits unlicensed commercial/derived-data use (`§B.2`) |
| PSX via Twelve Data or CapitalStake | **REQUIRES COMMERCIAL APPROVAL** | Technical coverage confirmed; licence/cost not finalized |
| XAUUSD via LBMA benchmark | **BLOCKED** | Explicit IBA licence requirement, independently reconfirmed (`§C.1`) |
| XAUUSD via vendor OTC spot | **REQUIRES COMMERCIAL APPROVAL** | Same vendor-terms gap as PSX |
| Any FX pair via a commercial vendor (OANDA, SBP-derived wrappers) | **FUTURE SCOPE** | No confirmed commercial terms; not part of v1 universe |
| FX via user-uploaded CSV | **READY FOR DEVELOPMENT** (pending the owner's approval of this as the MVP direction, GAP-001) | `docs/governance/CRITICAL_RISK_MITIGATION_PLAN.md §3.1` |

No status above changes anything Step 0.3/0.4 already found — this table is a **consolidation**, re-verified
against the same primary-source evidence, not a new research pass.

## 2. CSV — detailed assessment

| Item | Assessment |
|---|---|
| File format | CSV required for v1; Parquet planned, same canonical schema (`CANONICAL_DATA_MODEL.md §6`) |
| Validation | Full `docs/market-data/DATA_QUALITY_SPECIFICATION.md` check set applies identically to uploads — no reduced path |
| Currency and frequency | Explicit, user-declared at upload time; never inferred (`CANONICAL_DATA_MODEL.md §1`) |
| Provenance | `data_kind=user_supplied`, with the uploader's rights attestation recorded | 
| User responsibility | The platform does not verify the uploader's claimed rights beyond the attestation itself — this is the correct, and only honest, allocation of responsibility for a third-party file, confirmed consistent with `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1`'s "User-uploaded CSV/Parquet" row |

**Readiness: fully specified, zero licensing dependency.**

## 3. Synthetic data — detailed assessment

| Item | Assessment |
|---|---|
| Reproducibility | Seeded generation; same seed → identical series (`CANONICAL_DATA_MODEL.md §5`) |
| Statistical properties | Built directly on the already-specified GBM/correlated/stress-scenario conventions (`MATHEMATICAL_SPECIFICATION.md §3`), not a separate model |
| Clear labeling | `data_kind=synthetic` enforced as a canonical-model-level field, not a UI convention (`PRD-NFR-023`) |
| Test and educational use | Explicitly the intended use for persona P3 (derivatives learner) and for all automated test fixtures |

**Readiness: fully specified, zero licensing dependency.**

## 4. Binance — detailed assessment

| Item | Assessment |
|---|---|
| Technical access | Confirmed directly from primary documentation: `GET /api/v3/klines`, 16 intervals, max 1000 rows/request, no auth required |
| Rate limits | IP-based weight system confirmed; the exact numeric weight budget was **not** retrieved in Step 0.3 (would require a live `exchangeInfo` call) — flagged as outstanding, not invented |
| Historical data | Depth not stated in Binance's own docs; no pagination cursor exists, so bulk backfill needs an empirically-validated paging approach, not an assumed one |
| Commercial rights | **Unconfirmed** — two independent attempts (the Vision Dataset Terms PDF, the general Terms of Use pages) both failed to yield readable clause text |
| Display/redistribution restrictions | Unknown; defaulting to the stricter interpretation (no display beyond the owner) until confirmed, per this project's own stated principle of not assuming access implies rights |

**Readiness: development/internal only, pending written confirmation.**

## 5. PSX — detailed assessment

| Item | Assessment |
|---|---|
| Exchange licensing | PSX's own Data Services & Vending page states redistribution and commercial/derived-data use require PSX's prior approval and licence — confirmed verbatim, not inferred |
| Vendor licensing | Twelve Data confirms PSX coverage (XKAR) with a known Venture-tier price floor ($149/mo); CapitalStake is independently corroborated by PSX's own vendor list but publishes no pricing |
| Historical coverage | PSX states "all past trading sessions" exist but gives no specific depth figure; unconfirmed from a primary source |
| Derived-data rights | PSX's legal notice explicitly extends the licence requirement to derived data, not only raw feeds — a stricter position than a first-pass assumption might expect |
| Corporate actions / sessions | No adjustment methodology or exact session-hours confirmed from a PSX-primary source; a secondary vendor-stated schedule exists as a cross-check candidate only |

**Readiness: blocked directly; requires commercial approval via a named vendor path.**

## 6. XAUUSD — detailed assessment

| Item | Assessment |
|---|---|
| OTC spot vs. benchmark distinction | Explicitly and correctly maintained: the LBMA Gold Price is a once-daily, auction-based benchmark requiring an IBA licence for any valuation use; a vendor's continuously-updated OTC spot indicative price is a separate, licensable product |
| Vendor rights | Twelve Data business plan, same terms/price floor as PSX |
| Close conventions | Still an unconfirmed placeholder (17:00 America/New_York) — flagged, not asserted as fact |
| Historical coverage | Not independently re-verified for the recommended vendor in this review; carried forward from Step 0.3 |

**Readiness: benchmark path blocked; vendor OTC path requires commercial approval.**

## 7. FX — detailed assessment

| Item | Assessment |
|---|---|
| User-uploaded FX CSV | Fully specified (§5 of `FINAL_PRODUCT_FEASIBILITY_REVIEW.md`; `CRITICAL_RISK_MITIGATION_PLAN.md §3.1`) |
| Currency conventions | Explicit base/quote pair, explicit rate direction ("quote per 1 base unit"), never inferred |
| Stale rates | Same freshness-flagging mechanism as market data generally (`PRD-FR-021`) |
| Timestamp alignment | Uses the same calendar-alignment method already specified for mixed-calendar instrument returns |
| Missing conversion rates | Blocks the calculation explicitly; never defaults to 1:1 |

**Readiness: the user-uploaded path is READY FOR DEVELOPMENT, pending owner approval of the direction
(GAP-001); any commercial FX vendor path remains FUTURE SCOPE, unchanged.**

## 8. Consolidated conclusion

No source's status has changed from Step 0.3/0.4's findings. This review's contribution is organizing the
same, re-verified evidence against the exact five-status taxonomy this step requires, and confirming — by
re-derivation, not by repetition — that the MVP's chosen sources (CSV, synthetic, Binance-internal, and
FX-CSV pending approval) are precisely the sources with no outstanding commercial-approval requirement.
