# Target Users and Personas

Companion to `docs/product/PRODUCT_VISION.md §5/§10`. Personas are **hypotheses for design and prioritization**,
not market research findings — no persona-specific revenue or population figures are claimed.

## 1. Persona summary

| Persona | Category (per Vision §10) | Core jobs-to-be-done | Sophistication | Primary device |
|---|---|---|---|---|
| P1 — Hamza, the independent quant researcher | Research user | Explore return distributions; test stochastic models against PSX/crypto history; keep a reproducible lab notebook | High maths, moderate engineering | Desktop |
| P2 — Ayesha, the boutique financial analyst | Financial analyst | Build client portfolios; compute VaR/ES; produce defensible written reports quickly | Moderate maths, low-to-moderate engineering | Desktop |
| P3 — Omar, the derivatives learner | Educational | Understand option pricing and Greeks through a transparent, correctly-benchmarked tool rather than a black box | Developing maths, low engineering | Desktop/laptop |
| P4 — Sana, the desk risk analyst | Professional | Run daily/periodic VaR and stress tests for internal reporting; needs an audit trail | High maths and process rigor | Desktop, possibly scheduled/automated use |

## 2. Detailed personas

### P1 — Hamza, independent quant researcher
- **Background**: Self-taught or academically trained in quantitative finance; works alone or with a small
  online community; studies PSX equities and crypto as personal research, sometimes informing personal
  investing (not advised by the platform).
- **Goals**: Run many simulation variants quickly; compare models against each other and against theory;
  never lose track of which run used which assumptions.
- **Frustrations today**: Spreadsheets break down past a handful of assets; Python scripts work but aren't
  organized, and re-running an old script six months later gives a different answer because a library updated.
- **What "success" looks like**: A dashboard of saved runs, each one re-playable exactly; clear SE/CI on every
  Monte Carlo number; PSX data handled on its own calendar and in PKR without special-casing by hand.
- **Not needed**: team sharing, white-labeled reports, enterprise auth.

### P2 — Ayesha, boutique financial analyst
- **Background**: Runs a small independent advisory or works inside a small firm; serves a handful of clients
  directly; time-constrained; needs to look credible to clients who are not quants themselves.
- **Goals**: Build a client's multi-asset portfolio (possibly PSX + gold + crypto), compute risk metrics,
  export a clean report with a defensible methodology note.
- **Frustrations today**: Generic dashboards don't handle PKR/USD/USDT correctly; nothing produces a
  presentable PDF/CSV with the methodology attached; she can't easily explain *why* a number is what it is.
- **What "success" looks like**: A portfolio lab and risk lab that produce a report in minutes, not hours, with
  provenance and assumptions baked in so she can stand behind the number.
- **Not needed**: backtesting, advanced stochastic processes beyond what clients ask about.

### P3 — Omar, derivatives learner (advanced)
- **Background**: Graduate student or early-career quant; studying option pricing and stochastic calculus;
  wants to see Monte Carlo pricing converge to Black–Scholes with the maths shown, not hidden.
- **Goals**: Verify understanding by comparing MC and analytic prices; see Greeks computed multiple ways;
  understand *why* an estimator has the error it has.
- **Frustrations today**: Most "option pricing calculators" online show a single number with no methodology,
  no error bars, and no way to see the underlying simulation.
- **What "success" looks like**: An option pricing lab that is explicit about measure (P vs Q), shows SE/CI,
  and documents every formula's assumptions and limitations (per `docs/MODEL_VALIDATION.md`).
- **Not needed**: real licensed market data (synthetic/example data is often *preferable* for controlled
  learning per ADR-003); portfolio/backtesting features; team features.

### P4 — Sana, desk risk analyst
- **Background**: Works at a small fund, treasury desk, or internal research function; produces risk reports
  on a recurring cadence; answers to someone who will ask "how was this number calculated, and can we trust it."
- **Goals**: Historical/parametric/Monte Carlo VaR and ES with documented conventions; stress testing against
  named scenarios; an audit trail of every calculation (who ran it, when, with what data and parameters).
- **Frustrations today**: In-house spreadsheets have no version control and no reproducibility; nothing
  distinguishes "real data" from a data-quality workaround someone applied last quarter.
- **What "success" looks like**: Risk lab outputs that satisfy an internal reviewer's questions on their own,
  because provenance and methodology are attached automatically.
- **Not needed**: option pricing depth (may use it occasionally, not core); crypto markets (may be irrelevant
  to her mandate — this is a reminder that not every persona needs every instrument).

## 3. Persona-to-MVP-relevance

| Persona | Needs for MVP viability (see `docs/product/MVP_SCOPE.md`) |
|---|---|
| P1 | Data workspace (CSV/synthetic + at least one real source), simulation lab, saved/reproducible runs |
| P2 | Portfolio lab, risk lab (VaR/ES), basic report export — **the clearest commercial pull for paid use** |
| P3 | Option pricing lab with Black–Scholes benchmark and SE/CI — **the clearest "trust the maths" proof point** |
| P4 | Risk lab with documented VaR/ES conventions and audit trail — **likely V1/V2, not MVP** (needs auditability depth beyond MVP scope) |

P2 and P3's needs most directly motivate the MVP's two end-to-end workflows (Workflows C and D/E in
`docs/product/USER_WORKFLOWS.md`); P4's full needs (scheduled runs, deep audit trail) are deferred to V1/V2 as
reasoned in `docs/product/MVP_SCOPE.md §4`.
