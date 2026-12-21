# Phase 0 — Step 0.3: Market Data Feasibility, Provider Research and Licensing

| Field | Value |
|---|---|
| Scope | Research and documentation only. No source code, dependencies, database, or application config were touched. No API keys created. No paid subscriptions made. No sites scraped. |
| Date | 2026-12-20 |
| Documents read before research | `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`, `docs/product/PRODUCT_VISION.md`, `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md`, `docs/product/MVP_SCOPE.md`, `docs/product/USER_WORKFLOWS.md`, `docs/product/COMMERCIAL_STRATEGY.md`, `docs/product/PRODUCT_ROADMAP.md`, `docs/RISK_REGISTER.md`, `docs/DECISIONS.md` (ADR-006 located there) |

## 1. Executive summary

Market data remains the project's single largest unresolved commercial dependency, and this step's research
**sharpens rather than resolves** that picture. Binance's technical API surface is now verified directly
against primary documentation (klines parameters, intervals, rate-limit mechanics), but its **commercial
redistribution terms could not be confirmed** despite two direct attempts to read them — a materially different
finding from "Binance is free to use commercially," which this report does not conclude. PSX's own primary
sources are unusually explicit: redistribution and even *derived-data* commercial use require a PSX-granted
licence, and PSX's own Terms of Use separately and explicitly prohibit automated scraping — both findings
confirmed by direct, verbatim reads of PSX's own pages, not inferred. A named, PSX-corroborated local vendor
(CapitalStake) exists, and Twelve Data is confirmed to cover PSX commercially starting at a published
$149/month floor, though a "non-US data" approval step of unknown cost remains open. The LBMA Gold Price
benchmark is reconfirmed, independently of the prior research pass, to require an IBA usage licence for any
valuation/pricing use — ADR-008's decision to avoid it is validated again, not merely repeated. No FX source,
including PKR/USD, has confirmed commercial terms. **The MVP data strategy already recommended (CSV + synthetic
+ Binance for internal use only) is confirmed correct by this research, not changed by it** — it was already
the strategy that avoids every unresolved licensing question identified here.

## 2. Provider research findings

Full evidence, with verbatim quotes, source URLs, access dates, and confidence levels, is in
`docs/market-data/PROVIDER_RESEARCH.md`. Nineteen primary/secondary sources were consulted; eight were read by
direct fetch of the official page in this research pass (Binance klines docs, Binance rate-limit docs, PSX data
vending page, PSX terms of use, PSX disclaimer, Twelve Data business pricing, Twelve Data exchange list, LBMA
gold price pages, EODHD pricing and terms, CapitalStake docs) — more than originally planned, since the first
batch of fetches left several questions open and were followed up rather than left unresolved.

**Conflicts found between existing documents, as instructed to check for**: none of the existing product or
engineering documents were found to **contradict** each other on market data; `docs/PHASE_0_FEASIBILITY.md`'s
earlier desk research and ADR-008's resulting policy are **confirmed**, not contradicted, by this pass's
primary-source verification. The one genuine new tension surfaced is internal to PSX's own materials: the
"Data Services & Vending" page and the "Disclaimer"/"Terms of Use" pages describe copyright years and emphasis
slightly differently (noted in `PROVIDER_RESEARCH.md §B.3` as a minor, non-substantive inconsistency on PSX's
own site, not a conflict in this project's documents).

## 3. Binance assessment

- **Technical**: `GET /api/v3/klines`, 16 documented intervals (`1s` through `1M`), max `limit` 1000/default
  500, IP-weight 2, no authentication label (interpreted as public, not stated outright), IP-based rate limits
  with documented 429/418 escalation. **Confidence: High**, primary docs read and quoted.
- **Commercial/legal**: **unresolved.** The Binance Vision dataset-terms PDF could not have its text extracted;
  the general Terms of Use pages returned only site chrome, no clause text. **No redistribution, commercial-
  use, caching, or attribution clause was confirmed from any primary source in this pass.**
- **Disposition: DEVELOPMENT ONLY**, pending confirmation. This is the correct, already-adopted MVP posture
  (`docs/market-data/MVP_DATA_SOURCE_DECISION.md §2`) — this finding supports keeping it, not changing it.

## 4. PSX assessment

- **Redistribution/commercial use**: explicitly requires PSX's prior approval and licence; the legal notice
  explicitly extends this to **derived data**, not only raw feeds. **Confidence: High**, verbatim.
- **Scraping**: explicitly prohibited by PSX's own Terms of Use (automated tools/spiders/robots clause),
  independent of and in addition to the commercial-use restriction. **Confidence: High** for the verbatim
  portion read; **Medium** for the remainder of the page, which a fetch tool summarized rather than this
  research pass reading verbatim in full — flagged, not glossed over.
- **Named authorized vendors**: Capital Stake, Mach42, Mettis Global, ORCA Market Intelligence, Sarmaaya
  Financials — from PSX's own page. CapitalStake's self-claim of authorization is independently corroborated.
- **Third-party aggregator coverage**: Twelve Data confirmed (XKAR, EOD delay, Venture-tier minimum,
  $149/month floor, redistribution excluded, non-US-data approval of unknown scope/cost). EODHD: **coverage
  not confirmed** — explicitly flagged as unresolved rather than assumed from a prior pass's search snippet.
- **No pricing published anywhere by PSX itself.**
- **Disposition: BLOCKED (direct); REQUIRES COMMERCIAL APPROVAL (via Twelve Data or CapitalStake).**

## 5. XAUUSD assessment

- **LBMA Gold Price**: administered by IBA; a usage licence from IBA is explicitly required for valuation,
  pricing, or transactional use, confirmed independently from primary LBMA pages in this pass. Described as an
  auction-based benchmark (interpretation, not a verbatim "not real-time" statement, flagged as such).
- **Vendor OTC spot alternatives**: Twelve Data (same business-plan terms/price as PSX); MetalCharts/Metals-
  API/API Ninjas carried forward from the prior pass, **not re-verified by direct fetch in this pass**.
- **Disposition: BLOCKED (LBMA benchmark); REQUIRES COMMERCIAL APPROVAL (vendor OTC spot).**

## 6. FX assessment

- **PKR/USD**: no confirmed free, official, terms-clear API found. SBP publishes PDFs and a sign-in-gated
  portal; third-party wrappers exist over the same numbers but do not resolve SBP's own redistribution terms.
- **OANDA** (general FX candidate): redistribution restricted per a 2021-dated Terms of Use; a separate,
  regional API License Agreement governs actual API use, and its operative clauses were **not read in this
  pass** — carried forward as a search-result synthesis, Medium confidence, explicitly flagged as needing a
  direct primary read before reliance.
- **Disposition: FUTURE SCOPE** — consistent with ADR-006 already excluding FX from v1; not a new deferral
  decided by this report.

## 7. CSV and synthetic-data strategy

Fully specified in `docs/market-data/CANONICAL_DATA_MODEL.md §5/§6`: provider-independent import for CSV
(Parquet planned), multi-instrument/currency/frequency support via per-instrument dataset splitting, mandatory
rights attestation, and a synthetic generator built directly on the stochastic conventions already specified
in `docs/MATHEMATICAL_SPECIFICATION.md §3` (GBM, correlated assets, controlled volatility, deliberately
injected gaps/outliers/stress scenarios), with `data_kind = synthetic` enforced as a canonical-model-level
constraint, not merely a UI label.

## 8. Commercial licensing matrix

Full matrix with seven non-interchangeable rights categories (accessibility, personal use, internal commercial
use, display, redistribution, derived-data, storage/caching) plus attribution and cost, for every provider/
market researched, is in `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1`. Markets/providers that
**must remain disabled in commercial production** until permission is verified are listed in that document's
§2: PSX (any adapter), XAUUSD via LBMA, Binance beyond internal/development use, any FX pair, and EODHD (not
currently planned, recorded so it is not later assumed to cover PSX by default).

## 9. Canonical data model

Specified in `docs/market-data/CANONICAL_DATA_MODEL.md`, extending `docs/DATA_DICTIONARY.md §3/§4` with the
full bar field set (including `source_dataset_id` and `revision_of`, both newly added by this step),
asset-class-aware normalization rules (PSX has no DST, unlike the placeholder XAUUSD convention; crypto has no
calendar gaps by convention), and an explicit confirmation that zero/negative-price invalidity is scoped to the
current v1 asset classes, not asserted as a universal rule for every future instrument class. **Coverage check**
(§7 of that document): no gap found between the canonical schema and the initial v1 universe.

## 10. Data-quality framework

Specified in `docs/market-data/DATA_QUALITY_SPECIFICATION.md`: eleven quality dimensions, a five-level severity
model (CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL), and an explicit accept/quarantine/reject rule in which a
CRITICAL finding rejects the whole ingestion batch rather than silently dropping only the offending row (to
avoid the quality fix itself becoming a new silent-data-loss defect). §5 of that document specifies, in detail
and without touching any source file, exactly what a future fix of the confirmed NaN-acceptance defect
(`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`) must satisfy: an explicit non-finite check (not reliance on
comparison-operator NaN behavior), coverage of partial-null as well as all-null rows, a clear distinction
between "intentionally null volume" and "failed-to-parse NaN," and a regression test fixture that fails before
the fix and passes after it.

## 11. Provider architecture recommendation

Specified in `docs/market-data/MARKET_DATA_STRATEGY.md §2`: five separated responsibilities (adapters →
normalization → validation → storage → [entitlement | calculations]), with CSV and synthetic generation
feeding the same normalization/validation services as any provider adapter, rather than bespoke pipelines of
their own. No new technology is introduced; PostgreSQL (ADR-010) and the planned job-runner abstraction
(ADR-009) remain sufficient.

## 12. MVP data-source recommendation

**CSV upload + synthetic generation (production-ready today, commercially) + Binance (development/internal use
only, pending commercial confirmation)** — detailed in `docs/market-data/MVP_DATA_SOURCE_DECISION.md`, which
also specifies initial supported instruments/intervals (daily only), historical-data strategy, freshness
expectations, storage approach, fallback behavior (a clear "unavailable" state, never a silent synthetic
substitution presented as live), and the development-vs-production configuration gate. This recommendation
**confirms, and does not change,** the data strategy already adopted in ADR-008 and
`docs/product/MVP_SCOPE.md §2` — this report's contribution is the evidence, not a new decision.

## 13. ADR-006 review

Full review in `docs/market-data/MARKET_DATA_STRATEGY.md §3`. **Recommendation: APPROVE WITH MODIFICATIONS** —
add explicit text to ADR-006 that (a) XAUUSD means vendor OTC spot, never the LBMA benchmark, and (b) PSX
session-hours/calendar and the XAUUSD daily-close convention remain open, tracked Phase 2 items rather than
settled facts. **This report does not approve ADR-006 on the owner's behalf** — the recommendation is offered
for owner decision, as instructed.

## 14. Unresolved licensing questions

1. Does Binance's Terms of Use (or a separate, undiscovered API/market-data terms document) permit commercial
   display of Binance-sourced data to paying subscribers, and does it permit server-side caching/storage?
2. What is PSX's actual cost and process for a commercial-use licence covering PSO/HBL/OGDC/MEBL, and does a
   derived-data-only licence (e.g., showing computed returns rather than raw ticks) differ in terms or cost?
3. Does CapitalStake's own PSX licence permit it to sub-licence commercial display to a third-party SaaS
   platform's end users, and at what cost?
4. What does Twelve Data's "additional approval for non-US data" actually require and cost, specifically for
   PSX?
5. Does EODHD's platform include PSX coverage at all, under any plan?
6. What is IBA's cost/process for an LBMA Gold Price usage licence — or is the decision to avoid LBMA entirely
   (current recommendation) simply confirmed and this question dropped?
7. What do SBP's own published-data terms permit for third-party commercial redistribution?
8. What does OANDA's current (2026) regional API License Agreement actually permit and cost, and what are its
   country-eligibility restrictions?

Exact wording for each confirmation request is in `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §4`.

## 15. Technical and commercial risks

No new risk register entry was needed — this research strengthens the evidence behind existing entries
(`docs/RISK_REGISTER.md` R-01 PSX, R-02 vendor terms, R-03 LBMA, R-22 PKR/USD) without changing their
assessed likelihood/impact scores, which were already set appropriately cautious. One new, specific technical
risk surfaced: **Binance's klines endpoint has no documented pagination cursor** — a bulk historical-ingestion
implementation in Phase 2 must validate its own paging approach empirically rather than assume a community
convention is correct, or it risks silently missing or duplicating bars during a long backfill. This is
recorded in `docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §8` as an implementation note, not added as a
new numbered risk-register entry, since it is a Phase-2-implementation-level concern rather than a project-
level risk.

## 16. Documents created or updated

Created: `docs/market-data/MARKET_DATA_STRATEGY.md`, `docs/market-data/PROVIDER_RESEARCH.md`,
`docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md`, `docs/market-data/CANONICAL_DATA_MODEL.md`,
`docs/market-data/DATA_QUALITY_SPECIFICATION.md`, `docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md`,
`docs/market-data/MVP_DATA_SOURCE_DECISION.md`, and this audit file. **No existing document was modified** —
the Step 0.1 audit and all `docs/product/*` documents are preserved exactly as written in their prior steps,
per this step's explicit instruction.

## 17. Source bibliography

Full table (19 sources, each with organization, title, URL, access date, confidence, fact-vs-interpretation) is
in `docs/market-data/PROVIDER_RESEARCH.md`, final section. Not duplicated here.

## 18. Recommended next step

Owner review of: (a) the ADR-006 modification recommendation (§13), (b) the eight unresolved licensing
questions (§14) — deciding which to actually send to providers and when, and (c) the MVP data-source
recommendation (§12), which requires no new owner decision beyond confirming it since it matches the already-
adopted strategy. Subject to that review, Phase 0 Step 0.4 (per the existing phase plan) is the logical next
step — **not started**, per this step's instructions.

**STOP. Awaiting project-owner review before Phase 0 Step 0.4.**
