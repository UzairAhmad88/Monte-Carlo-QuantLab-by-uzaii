# Product Vision — Monte Carlo QuantLab

| Field | Value |
|---|---|
| Phase | 0 — Step 0.2 (Product discovery) |
| Date | 2026-12-20 |
| Status | Draft, awaiting owner approval |
| Preconditions read | `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md` (technical state), `docs/PRD.md` (Phase 0 draft PRD), `docs/DECISIONS.md` (ADR-001–013) |

This document defines **why** Monte Carlo QuantLab exists and for whom. It does not repeat the engineering
scope already in `docs/PRD.md` or `docs/REQUIREMENTS.md`; it sits one layer above them, and those documents are
read as already-established context, not superseded. Where this document's commercial framing and
`docs/PRD.md`'s engineering framing could be read as disagreeing, `docs/PRD.md §6` (release slices R0/R1/R2)
and the accepted/proposed ADRs remain authoritative until the owner says otherwise — see §7 "Reconciliation."

## 1. Product vision

A quantitative research workbench in which **every number a user sees can answer three questions**: where did
the data come from, what model and assumptions produced this result, and how uncertain is it. Monte Carlo
QuantLab exists because the tools most individual and small-team quantitative researchers actually use —
spreadsheets, ad hoc notebooks, generic charting dashboards — answer none of those three questions reliably,
especially once a workflow spans more than one market (e.g., a PSX equity, a gold position, and a crypto
holding together).

## 2. Product mission

Give researchers, analysts and advanced learners working across Pakistani and global markets a single place to:
retrieve and validate market data with its provenance intact; run Monte Carlo simulations and derivative pricing
with their statistical uncertainty always visible; build and risk-measure multi-asset, multi-currency portfolios;
and reproduce any past result exactly, months later, from a stored record.

## 3. Product positioning

- **Category**: quantitative research and decision-support software for finance — not a trading platform, not
  a robo-advisor, not a brokerage, and not a regulated risk-management system of record.
- **Positioning statement**: *For quantitative researchers and financial analysts who need to understand
  uncertainty, not just compute a number, Monte Carlo QuantLab is a research platform that keeps data
  provenance, model assumptions and statistical error visible on every result — unlike spreadsheets and generic
  dashboards, which hide all three.*
- **Explicit non-positioning** (per ADR-005 and `docs/PRD.md §4`): not investment advice, not a forecast
  guarantee, not a regulated system, no trade execution.

## 4. Target market

Two overlapping segments, reflecting the platform's dual-market design (ADR-006):

1. **Pakistan-market-aware quantitative research**: Pakistani finance students, researchers and boutique
   analysts who today have almost no professional-grade tooling that treats PSX instruments as first-class
   (correct calendar, PKR handling, corporate actions) rather than an afterthought in a US-centric platform.
2. **Multi-asset research generalists**: individuals and small research teams who work across equities,
   commodities (gold) and crypto and want one tool that keeps each asset's currency, calendar and data
   provenance distinct rather than silently normalized away (ADR-004).

These are hypotheses about demand, not validated market-sizing claims — see §8.

## 5. Target customer profiles

| Profile | Description | Primary need | Willingness to pay (hypothesis) |
|---|---|---|---|
| Independent quant researcher | Builds and tests models for personal research, a blog, or a portfolio of personal capital | Correct maths, reproducibility, transparent uncertainty | Low–moderate; price-sensitive |
| Boutique financial analyst / small advisory | Prepares client-facing analysis for a small number of clients | Professional-looking reports, portfolio/risk tooling, defensible methodology | Moderate; values time saved |
| Derivatives researcher / quant finance student (advanced) | Studies or teaches option pricing, stochastic processes | Mathematical depth, worked benchmarks, explainability | Low; may need educational pricing |
| Risk/portfolio analyst at a small fund or treasury desk | Needs VaR/ES, stress testing, scenario analysis for internal reporting | Methodology rigor, audit trail, backtesting | Moderate–high; organizational budget |

See `docs/product/TARGET_USERS_AND_PERSONAS.md` for persona-level detail and the educational-vs-professional
distinction required by this task.

## 6. User problems

1. Spreadsheets and notebooks silently drop or misinterpret missing trading sessions, corporate actions, and
   mixed currencies — producing confidently wrong numbers (directly evidenced by the audit's finding that the
   current scaffold's own OHLCV validator accepts an all-missing row, and that its return functions silently
   drop data gaps).
2. Monte Carlo results are usually shown as a single number, hiding the sampling error that determines whether
   the number means anything.
3. There is no single tool that treats PSX, OTC gold and USDT-quoted crypto as three genuinely different market
   structures (different calendars, different currencies, different conventions) rather than forcing them into
   one US-equity-shaped data model.
4. Research results are rarely reproducible: re-running "the same" analysis six months later, with different
   library versions or a different data pull, silently gives a different answer with no record of what changed.

## 7. Value proposition

Monte Carlo QuantLab's value is **trustworthiness under uncertainty**, not speed or breadth of coverage: every
result ships with its data provenance, its model's validation status, and its statistical error, and every run
can be reproduced exactly from a stored manifest (ADR-012).

## 8. Core differentiators

| Differentiator | Why it matters | Evidence/status |
|---|---|---|
| Provenance-first data model | No series is ever shown without knowing where it came from and whether it is real, delayed, synthetic, or user-supplied | Specified in `docs/DATA_DICTIONARY.md`; **not yet implemented** per the Step 0.1 audit |
| Uncertainty always visible | Every Monte Carlo result reports standard error and a confidence interval, not just a point estimate | Specified in `docs/MATHEMATICAL_SPECIFICATION.md §4`; **not yet implemented** |
| Multi-market, currency-honest design | PSX (PKR), gold (USD), crypto (USDT) kept distinct rather than normalized away | ADR-004 (accepted); registry proposed in ADR-006 |
| Reproducibility by default | Every run is an immutable, re-playable record | ADR-012 (proposed) |
| Benchmarked, not just implemented, models | Every pricing/risk model is checked against an independent analytical or published reference before being shown to a user | `docs/MODEL_VALIDATION.md`; currently every model is `unvalidated` |

These differentiators are **design commitments the product has not yet delivered** — they describe the gap
between the current scaffold and the product, not a claim about what exists today.

## 9. Intended commercial use cases

- A researcher runs and compares stochastic models against PSX and gold history, with every run saved and
  reproducible, replacing a personal spreadsheet workflow.
- A boutique analyst produces a client-facing portfolio risk report (VaR/ES, stress scenarios) with
  attached provenance and methodology notes.
- An advanced learner uses the platform's worked benchmarks (e.g., Black–Scholes vs. Monte Carlo) as a
  transparent, correctly-implemented reference rather than a black box.
- A small desk backtests a systematic strategy on PSX/crypto data with explicit look-ahead and survivorship
  guards, producing a defensible written record of the test.

## 10. User category distinctions (not identical functionality)

| Category | Needs the full engine? | Needs real/licensed data? | Needs reports/export? | Needs team features? |
|---|---|---|---|---|
| Educational / learner | Partial — core simulation and pricing, with explanation | No — synthetic data is often preferable for controlled learning | Rarely | No |
| Research user (individual) | Yes — full simulation, pricing, portfolio, risk | Yes, or their own uploaded CSV | Sometimes | No |
| Financial analyst (boutique) | Yes | Yes — licensed/real data is essential for client-facing work | Yes — polished export is core to their job | Occasionally (small team) |
| Professional / desk user | Yes, plus backtesting and scenario tooling | Yes, with strict provenance and audit requirements | Yes | Yes — the primary driver of a team tier |

This table is the basis for `docs/product/MVP_SCOPE.md §/commercial segmentation` and
`docs/product/COMMERCIAL_STRATEGY.md`'s tiering recommendation: it should not be assumed that the MVP must
serve every category equally.

## 11. Reconciliation with existing documents

- `docs/PRD.md §6` already defines release slices R0 (internal), R1 (private beta), R2 (commercial launch).
  This document's MVP/V1/V2/Future framing (`docs/product/MVP_SCOPE.md`) is a **feature-level refinement inside
  that same release-slice structure**, not a replacement for it: MVP ≈ the feature subset that makes R1 viable;
  V1 ≈ R1's full scope; V2 and Future extend beyond R1/R2.
- ADR-006 (v1 instrument universe: PSO, HBL, OGDC, MEBL, XAUUSD, BTCUSDT, ETHUSDT) is **still proposed, not
  accepted**, as of this document. Everything here assumes that universe will be approved; if the owner changes
  it, this document's instrument references update accordingly without changing its structure.
- No previously accepted technical decision (ADR-001–005) is altered by this document.

## 12. Open questions for the owner

See the consolidated list in the final chat report for this step; they are not repeated here to avoid drift
between documents.
