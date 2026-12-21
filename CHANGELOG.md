# Changelog

Format based on Keep a Changelog; versions follow Semantic Versioning.

## [Unreleased]

### Added
- Phase 0 documentation: MASTER_ROADMAP, PRD, MODEL_VALIDATION, RISK_REGISTER, RELEASE_CHECKLIST,
  SECURITY_POLICY, CHANGELOG; expanded PHASE_0_FEASIBILITY into a full feasibility and readiness report.

### Changed
- Refined README, PROJECT_BLUEPRINT, PROJECT_TRACKER, REQUIREMENTS, ARCHITECTURE, DECISIONS (ADR-006–013 proposed),
  MATHEMATICAL_SPECIFICATION, DATA_DICTIONARY, API_SPECIFICATION, TESTING_STRATEGY.

### Removed
- `docs/SECURITY_AND_DATA_POLICY.md`, merged into `docs/SECURITY_POLICY.md`.

No application code was changed in Phase 0.

## [0.1.0] — scaffold (received before Phase 0)

- FastAPI app with `/health` and a static `/api/v1/instruments` list.
- React/Vite single-page shell.
- Prototype engine functions: PCG64 RNG, terminal GBM, European payoffs, discounted mean, historical VaR/ES,
  returns/volatility, OHLCV validation.
- 10 tests (1 failing on current dependency versions; see PHASE_0_FEASIBILITY F-03).
