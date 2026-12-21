# Project Blueprint

**Monte Carlo QuantLab** is a commercial-grade quantitative research platform: real market data with provenance,
statistical analysis, Monte Carlo simulation, derivative pricing, portfolio risk, scenario analysis, backtesting
and reproducible experiments.

## Where to find what (single source of truth per topic)

| Topic | Document |
|---|---|
| Why / for whom / MVP scope | PRD.md |
| What must be built, with acceptance criteria | REQUIREMENTS.md |
| Phase sequence and gate criteria | MASTER_ROADMAP.md |
| Current status, findings, open decisions | PROJECT_TRACKER.md |
| System design | ARCHITECTURE.md |
| Decisions and their rationale | DECISIONS.md |
| Formulas and conventions | MATHEMATICAL_SPECIFICATION.md |
| Model approval evidence | MODEL_VALIDATION.md |
| Data schemas and registry | DATA_DICTIONARY.md |
| API conventions and endpoints | API_SPECIFICATION.md |
| Test approach and tolerances | TESTING_STRATEGY.md |
| Security and data-use rules | SECURITY_POLICY.md |
| Risks | RISK_REGISTER.md |
| Change history | ../CHANGELOG.md |
| Release gate | RELEASE_CHECKLIST.md |
| Phase 0 evidence | PHASE_0_FEASIBILITY.md |

## Application areas

Overview dashboard · Market explorer · Data workspace · Simulation lab · Option pricing lab · Portfolio lab ·
Risk lab · Quantitative research lab · Reports · Settings & account (PRD §5).

## Initial markets (ADR-006, proposed)

PSX equities (PSO, HBL, OGDC, MEBL), XAUUSD, BTCUSDT, ETHUSDT. Extensible to further PSX equities, FX,
international equities, ETFs, indices and commodities.

## Out of scope for the initial release

Trade execution, brokerage account management, personalised investment advice (ADR-005, PRD §8).
