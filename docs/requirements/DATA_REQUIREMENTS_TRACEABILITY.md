# Data Requirements Traceability

Cross-checks `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` (market-data/validation categories, `PRD-FR-007…
028`) against the Step 0.3 market-data specifications (`docs/market-data/*`), per this step's explicit list of
items to validate.

## 1. Field-by-field cross-check

| Item (per this step's instructions) | Specified where | Cross-checked against a PRD-FR? | Consistent? |
|---|---|---|---|
| Instrument identity | `docs/DATA_DICTIONARY.md §2` (`instrument_id`, `symbol`, ...) | `PRD-FR-007` | ✅ Consistent |
| Provider identity | `docs/market-data/CANONICAL_DATA_MODEL.md §1` (`provider_id`) | `PRD-FR-016` | ✅ Consistent |
| Dataset identity | `DATA_DICTIONARY.md §3` (`dataset_id`, `version`); `CANONICAL_DATA_MODEL.md §1` adds `source_dataset_id` | `PRD-FR-016`, `PRD-FR-092` | ✅ Consistent — the two documents' fields are additive, not conflicting (confirmed by direct re-read) |
| Data status | `CANONICAL_DATA_MODEL.md §1` (`data_status`: `pending/valid/quarantined/rejected`) | `PRD-FR-027` | ✅ Consistent |
| Timestamp and timezone | `CANONICAL_DATA_MODEL.md §3.1` (asset-class-aware UTC/DST rules) | `PRD-FR-016` (implicitly, via provenance) | ✅ Consistent, though **no PRD-FR explicitly names timezone correctness as its own acceptance criterion** — see GAP-020 below |
| Frequency | `DATA_DICTIONARY.md §1` enum; `CANONICAL_DATA_MODEL.md §1` | Implicit in `PRD-FR-015` ("historical daily OHLCV") | ✅ Consistent |
| Currency | `CANONICAL_DATA_MODEL.md §1` (`quote_currency`, never assumed from instrument alone); ADR-004 (USDT ≠ USD) | `PRD-FR-057` (portfolio conversion) | ✅ Consistent, though see GAP-001 (feasibility, not a field-definition issue) |
| OHLCV integrity | `DATA_QUALITY_SPECIFICATION.md §1` (validity/OHLC-integrity checks) | `PRD-FR-024` | ✅ Consistent |
| Missing observations | `DATA_QUALITY_SPECIFICATION.md §1` (completeness checks); `CANONICAL_DATA_MODEL.md §4` | `PRD-FR-025` | ✅ Consistent |
| Duplicate observations | `DATA_QUALITY_SPECIFICATION.md §1` (uniqueness check); `CANONICAL_DATA_MODEL.md §3.6` | `PRD-FR-024` | ✅ Consistent |
| Corporate actions | `DATA_DICTIONARY.md §5`; `CANONICAL_DATA_MODEL.md §3.3` | `PRD-FR-019` | ✅ Consistent, though `CANONICAL_DATA_MODEL.md §3.3` itself flags that the authoritative adjusted-series source is **unconfirmed** — this is a Step 0.3 research gap, already disclosed there, not a new finding |
| Provenance | `DATA_DICTIONARY.md §3`; `CANONICAL_DATA_MODEL.md §2` | `PRD-FR-016` | ✅ Consistent |
| Data quality status | `DATA_QUALITY_SPECIFICATION.md §3` (accept/quarantine/reject) | `PRD-FR-026`, `PRD-FR-027` | ✅ Consistent |
| Licensing restrictions | `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1/§3`; `DATA_DICTIONARY.md §1` (`availability` enum) | `PRD-FR-009, 017, 018, 022, 087` | ✅ Consistent |
| User-uploaded datasets | `CANONICAL_DATA_MODEL.md §6` | `PRD-FR-013` | ✅ Consistent |
| Synthetic dataset labelling | `CANONICAL_DATA_MODEL.md §5`; ADR-003/008 | `PRD-FR-014` | ✅ Consistent |

## 2. Live / delayed / historical / synthetic / user-supplied — distinction check

The `data_kind` enum (`DATA_DICTIONARY.md §1`: `live, delayed, historical, synthetic, user_supplied`) is
**identically restated** in `CANONICAL_DATA_MODEL.md §2` — confirmed by direct comparison of both documents'
text, no drift found. Every PRD-FR that displays or exports data (`PRD-FR-016, 085, 087`) requires this field
to be shown — **the distinction the task asks for is fully and consistently specified.**

## 3. Commercial restrictions enforceable by the application, not just described — verification

Checked directly against the architecture (not merely the data-dictionary text, since Task 6 specifically asks
whether enforcement is *in the application*, not only documented): `docs/architecture/SECURITY_ARCHITECTURE.md
§9` places the `availability` gate at the **repository/service layer**, the same layer as per-user data
isolation — **confirmed**, this is not a UI-only convention. `PRD-FR-087`'s "blocked with an explanation" and
`PRD-FR-009`'s "not selectable for real-data workflows" both have a named enforcement point
(`MARKET_DATA_ARCHITECTURE.md §3`'s dataset-record-based entitlement check). **No PRD-FR was found that
describes a commercial restriction without a corresponding architectural enforcement point.**

## 4. Discrepancies found between Step 0.3 research and PRD-FR dependency citations

| PRD-FR | Cited dependency | Step 0.3 finding | Discrepancy |
|---|---|---|---|
| PRD-FR-057 | "FX source (open item, `docs/PHASE_0_FEASIBILITY.md §5.1`)" | `docs/market-data/MVP_DATA_SOURCE_DECISION.md §1` (Step 0.3, more recent and more specific) classifies FX as **FUTURE SCOPE**, not merely "open" | The PRD-FR's citation points to the *older*, less specific Step-0-general feasibility document rather than the newer, more authoritative Step 0.3 market-data decision — a **stale cross-reference**, not only a feasibility gap (restates GAP-001 from the data-citation angle) |
| PRD-FR-018 | "ADR-008" | `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1` (Step 0.3) gives the specific, concrete vendor path (Twelve Data, $149/mo floor) that ADR-008 alone does not state | Not a discrepancy, but an **opportunity to cross-reference the more specific, newer document** — Low-severity documentation-currency note, not a defect |

## 5. Gap register entries originating from this document

GAP-001 (restated with the stale-citation angle above), GAP-020 (new: no PRD-FR explicitly tests
timezone/DST correctness as its own acceptance criterion, even though `CANONICAL_DATA_MODEL.md §3.1` specifies
asset-class-specific DST rules in detail — Low-Medium severity, propose adding a timezone-correctness check to
`PRD-FR-024`'s or a new requirement's acceptance criteria before Phase 2 sign-off).
