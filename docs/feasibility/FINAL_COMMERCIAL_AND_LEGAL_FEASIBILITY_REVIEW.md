# Final Commercial and Legal Feasibility Review

Separates technical, commercial, legal, and operational feasibility explicitly, per this step's instruction
("a project can be ready to start engineering while still having unresolved market-data licensing and legal
questions"). **No claim of legal compliance is made anywhere in this document.**

## 1. The four feasibility dimensions, kept separate

| Dimension | Question it answers | Current state |
|---|---|---|
| **Technical feasibility** | Can the engineering be built as specified? | **Ready** — see `FINAL_TECHNICAL_FEASIBILITY_REVIEW.md` |
| **Commercial feasibility** | Is there a credible, honestly-labelled path to revenue? | **Hypothesis-stage, explicitly labelled as such** — not yet validated with a real user, not a blocker to building |
| **Legal feasibility** | Does the product's data use, positioning, and data handling avoid known legal exposure? | **Several open questions, routed to counsel, not yet answered** |
| **Operational feasibility** | Can the product actually be run, supported, and recovered once live? | **Specified, not yet built** (backup/restore, support process, retention policy) |

**The key separation this review makes explicit**: Phase 1–12 engineering work depends on **none** of the
legal or commercial unknowns below — it depends only on technical feasibility, which is Ready. Phase 13–15
(security hardening, launch) depend on all four.

## 2. Market-data licensing (commercial + legal)

Unchanged from `FINAL_MARKET_DATA_FEASIBILITY_REVIEW.md §1`: PSX and XAUUSD vendor paths require commercial
approval (cost/terms unconfirmed); Binance's commercial terms are unconfirmed; the LBMA benchmark and any
commercial FX vendor are explicitly excluded or deferred. **This is a commercial-negotiation and (for the
scope/wording of any eventual licence) a legal-review matter, not an engineering one.**

## 3. Commercial display rights, redistribution, derived-data restrictions

PSX's own legal notice is the strictest and clearest finding in this entire project's research: it explicitly
covers **derived data**, not only raw feeds. This means even a computed statistic (e.g., "PSO's 30-day
volatility") derived from PSX data would need the same licence as displaying the raw price — a stricter
constraint than a naive reading of "we only show our own calculations" would assume. This is **confirmed
understood and already reflected** in `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1`'s "Derived-
data rights" column — no gap found in how this project's documentation treats it.

## 4. User-uploaded dataset responsibility

Already correctly allocated: the platform relies on the uploader's own rights attestation and does not
itself verify third-party rights claims (`FINAL_MARKET_DATA_FEASIBILITY_REVIEW.md §2`). This is the standard,
defensible allocation for a user-generated-content feature; it is **not** a loophole around PSX/vendor
licensing, since an uploader who uploads PSX data they do not have rights to is violating *their own*
agreement with PSX, not using a platform-granted licence — a fact the attestation mechanism is designed to
make explicit, not obscure.

## 5. Vendor dependence

`RISK-COM-03` (vendor dependency, both PSX and XAUUSD plausibly routing through the same vendor relationship)
remains `Open`, correctly scored Moderate (6), not Critical — a single-vendor dependency is a real but
manageable business risk at this stage, with at least one alternative vendor identified per market
(`docs/market-data/PROVIDER_RESEARCH.md`).

## 6. Subscription assumptions

`docs/product/COMMERCIAL_STRATEGY.md §3`'s two-tier model remains an explicitly-labelled hypothesis. This
review finds no basis to either validate or invalidate it further — that evidence can only come from real
users, which do not yet exist. **This is correctly deferred, not avoided.**

## 7. Infrastructure costs

No cost model exists; none is needed before Phase 12 produces real usage data to estimate against
(`RISK-COM-06`). Building a cost model now, before any measured load exists, would itself be speculative in
a way this project's own principles (no invented performance/cost figures) explicitly discourage.

## 8. Financial-advice perception

ADR-005 (no execution) and the mandatory disclaimer requirement (`PRD-FR-090`) are the structural mitigations
already in place at the specification level. The residual exposure (`RISK-COM-05`, score 8, Moderate) is
real and explicitly routed to legal review of the disclaimer's actual wording before launch — not resolved by
this review, since that wording has not been drafted or reviewed by counsel.

## 9. Privacy and retention

**The retention period itself is not decided anywhere in this project** — `PRD-NFR-014` and `RISK-SEC-09`
both correctly identify this as an explicit owner/legal decision, not an engineering gap. This review does not
propose a specific number (e.g., "90 days"), consistent with not inventing a figure the owner and counsel have
not actually considered.

## 10. Legal-review requirements — consolidated (not new, cross-referenced)

The five questions already recorded in `docs/product/COMMERCIAL_STRATEGY.md §5` remain the complete list this
review found: (1) cross-border PSX licensing implications, (2) whether risk/VaR outputs could be construed as
advice without further-reviewed disclaimer language, (3) billing/tax implications of the chosen model, (4)
upload-attestation liability, (5) BYO-key liability (V2). **No sixth question was discovered in this review.**

## 11. What does and does not block Phase 1

| Blocks Phase 1? | Item |
|---|---|
| **No** | Every item in this document — none requires PSX/XAUUSD/FX licensing, counsel engagement, or a validated commercial model. Phase 1 is pure engineering foundation work (Git, dependency locks, boundary enforcement, fixing confirmed defects) |
| **No** | The MVP's own data strategy (CSV/synthetic/Binance-internal) needs none of the open commercial/legal items resolved |
| **Yes, before Phase 15 (launch)** | Every item in §2–§10 above |

This is the single clearest expression of this step's instruction to separate engineering readiness from
commercial-launch readiness: **the two are almost entirely independent at this project's current stage.**
