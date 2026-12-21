# Market Data Strategy — Index and Architecture Recommendation

Top-level entry point for this folder, analogous to `docs/PROJECT_BLUEPRINT.md` for the project as a whole.
Cross-references rather than duplicates the other `docs/market-data/*` documents and the existing
`docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, and `docs/DECISIONS.md`.

## 1. Where to find what

| Topic | Document |
|---|---|
| Evidence: what each provider's official docs/terms actually say | `PROVIDER_RESEARCH.md` |
| Licensing matrix and exact confirmation requests to send | `LICENSING_AND_COMMERCIAL_RIGHTS.md` |
| Canonical schema and normalization rules | `CANONICAL_DATA_MODEL.md` |
| Measurable quality checks and the NaN-defect fix requirements | `DATA_QUALITY_SPECIFICATION.md` |
| Provider-independent adapter contract (not implemented) | `PROVIDER_ADAPTER_SPECIFICATION.md` |
| What to actually build first and why | `MVP_DATA_SOURCE_DECISION.md` |
| Full audit report for this step | `../audits/PHASE_0_STEP_0_3_MARKET_DATA_AUDIT.md` |

## 2. Provider-independent architecture recommendation (Task 7)

Builds on, and does not revise, `docs/ARCHITECTURE.md §1/§4` (dependency rule; job execution) and
`docs/MASTER_ROADMAP.md` Phase 2's deliverables. The market-data subsystem decomposes into five
**separated** responsibilities, matching the task's explicit instruction to keep acquisition, storage,
validation, financial calculation, and commercial-display entitlement apart:

```
Instrument registry  →  Provider adapters (PROVIDER_ADAPTER_SPECIFICATION.md)
                              │  provider-native response
                              ▼
                     Normalization service  (produces CANONICAL_DATA_MODEL.md §1 rows;
                              │                one implementation serves every adapter)
                              ▼
                      Validation service    (DATA_QUALITY_SPECIFICATION.md;
                              │               produces data_status + quality report)
                              ▼
                   Historical data storage   (PostgreSQL per ADR-010; dataset/provenance
                              │               per DATA_DICTIONARY.md §3)
                              ▼
          ┌───────────────────┴────────────────────┐
          ▼                                         ▼
  Commercial display entitlement            Financial calculations
  (LICENSING_AND_COMMERCIAL_RIGHTS.md §3;    (quantlab_engine / analytics —
   availability flag per instrument×account;  consumes only validated canonical
   independent of data_status)                rows, per ARCHITECTURE.md §1's
                                               dependency rule)
```

- **Provider adapters** never write to storage and never decide entitlement — confirmed consistent with
  `docs/ARCHITECTURE.md §2`'s existing rule ("market_data adapters never write to the DB; ingestion services
  do").
- **CSV import and synthetic generation** sit alongside provider adapters, feeding the *same* normalization
  and validation services, rather than each having a bespoke pipeline (`CANONICAL_DATA_MODEL.md §6/§5`,
  `PROVIDER_ADAPTER_SPECIFICATION.md §8`).
- **Dataset versioning**: each ingestion/upload/generation creates a new dataset version, never an in-place
  mutation (`CANONICAL_DATA_MODEL.md §3.6`), which is what makes `docs/DECISIONS.md` ADR-012's reproducibility
  guarantee possible at the data layer, not only at the simulation-run layer.
- **Freshness monitoring and retry/rate-limit handling** are generic services that read each adapter's
  declared capabilities (`PROVIDER_ADAPTER_SPECIFICATION.md §5/§7`) rather than being hard-coded per provider.
- **No new technology is introduced** by this recommendation: PostgreSQL (already accepted, ADR-010) and the
  already-planned job-runner abstraction (ADR-009) are sufficient; this step does not propose adding a
  message queue, a separate data warehouse, or any other new infrastructure component.

## 3. ADR-006 review (Task 11)

**ADR-006** (`docs/DECISIONS.md`): *"v1 = PSO, HBL, OGDC, MEBL (PSX), XAUUSD, BTCUSDT, ETHUSDT. The registry
stays extensible, and the others are registered as future instruments, disabled by default."* Status:
Proposed, not yet approved by the owner.

### 3.1 Are its assumptions supported by the provider research?

- **PSX instruments**: supported as a *target* universe, but this research pass **strengthens, not weakens,
  the case that PSX display requires a signed licence** before any of PSO/HBL/OGDC/MEBL can be shown to a
  non-owner user (`PROVIDER_RESEARCH.md §B.2`, a more explicit and stricter finding than the prior desk-
  research pass had established — the legal notice explicitly covers *derived data*, not only raw feeds).
  ADR-006's instrument choice is not undermined, but it was already correctly paired with ADR-008's
  "no display without a licence" posture, and this research reinforces that pairing rather than questioning
  the instrument choice itself.
- **XAUUSD**: supported, with the LBMA-avoidance decision (ADR-008) now independently reconfirmed by primary
  LBMA/IBA sources (`PROVIDER_RESEARCH.md §C.1`) and a concrete vendor alternative identified (Twelve Data,
  same vendor relationship as PSX, a potential efficiency).
- **BTCUSDT, ETHUSDT**: supported technically with unusually strong documentation
  (`PROVIDER_RESEARCH.md §A.1/§A.2`); the one gap is that Binance's *commercial* terms remain unconfirmed
  (§A.3) — this affects the **MVP data strategy** (already correctly scoped to development/internal use only,
  `MVP_DATA_SOURCE_DECISION.md §2`), not ADR-006's instrument choice itself.

### 3.2 Are MVP and future markets clearly separated?

Yes — ADR-006 itself already separates v1 from "future instruments, disabled by default," and this is
consistent with, and operationalized by, the `availability` field specified in `docs/DATA_DICTIONARY.md §2`
and used throughout `LICENSING_AND_COMMERCIAL_RIGHTS.md §3`. No gap found.

### 3.3 Are currency and exchange conventions sufficiently defined?

**Partially.** `docs/DATA_DICTIONARY.md §2.1` already flags PSX fields with a "★ verify against source"
marker. This research pass adds specific, still-open items:
- PSX exact session hours/calendar: **not confirmed from a PSX-primary source** in this pass
  (`PROVIDER_RESEARCH.md §B.4`); a secondary vendor-stated schedule exists (Twelve Data, §B.6) but is not
  authoritative.
- XAUUSD daily-close convention: **still a placeholder**, not confirmed from any primary source in this or the
  prior pass.
- PSX corporate-action adjustment methodology: **unconfirmed** which source's adjusted series (if any) is
  authoritative (`CANONICAL_DATA_MODEL.md §3.3`).

These are **pre-existing open items that this research pass could not fully close**, not new problems with
ADR-006 — they belong to Phase 2 implementation, flagged here so they are not silently assumed resolved.

### 3.4 Does it create unnecessary dependencies?

No new dependency concern was found. Three calendars (PSX, OTC 24×5, crypto 24×7) remain the correct count, as
ADR-006 already states, and this research pass did not surface a need for a fourth.

### 3.5 Recommendation

**APPROVE WITH MODIFICATIONS** — specifically, modify ADR-006's text to explicitly note (rather than leave
implicit) that:
1. XAUUSD means a **vendor-sourced OTC spot indicative price**, never the LBMA benchmark, consistent with
   ADR-008 but worth stating directly in ADR-006 itself since it is the instrument-selection decision, not
   only the data-sourcing decision.
2. PSX session-hours/calendar and XAUUSD daily-close convention remain **open, tracked items** for Phase 2,
   not settled facts — ADR-006's "Consequences: Three calendars to support" line should add a pointer to
   `docs/market-data/MARKET_DATA_STRATEGY.md §3.3` rather than implying the calendars are already fully
   specified.

This is **not** a silent approval on the owner's behalf — the recommendation is offered for the owner's
decision, per this step's explicit instruction not to approve ADR-006 unilaterally.

## 4. What this document does not change

No accepted or proposed ADR, no accepted risk-register entry, and no prior document's structure is altered by
this strategy document; it is additive and cross-referencing only, per this step's "preserve existing
documentation" instruction.
