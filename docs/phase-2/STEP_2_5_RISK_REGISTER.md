# Phase 2, Step 2.5 — Risk Register

> **Status: `IMPLEMENTED & VERIFIED (2026-12-22) — ALL 8 MITIGATIONS IN PLACE`**

| ID | Risk | Severity | Mitigation |
|---|---|---|---|
| `S2.5-R-01` | Modifying Phase 1 `ohlcv.py` breaks strict date-only contract / 766-line test baseline | High | Keep `ohlcv.py` untouched; put new daily path in `daily.py` |
| `S2.5-R-02` | Routing numeric strings through `float()` loses precision | High | Direct `str → Decimal` parser with zero `float` intermediary |
| `S2.5-R-03` | Silently treating naive timestamps or unconfirmed daily dates as UTC midnight | Critical | Fail/quarantine with `ts_utc=None` & `analytical_eligible=False` |
| `S2.5-R-04` | Silently sorting out-of-order rows or dropping duplicates | High | Preserve `source_row_number` order; emit `HIGH`/`CRITICAL` issues |
| `S2.5-R-05` | Flagging real-market holiday gaps as defects without an exchange calendar | Medium | Reserve deterministic gap flags for fixed-interval/uniform-UTC sources; `INFORMATIONAL` otherwise |
| `S2.5-R-06` | Unbounded `DataQualityIssue` list on pathological uploads | Medium | Cap at `10,000` detail rows with explicit `issues_truncated=True` |
| `S2.5-R-07` | Treating `ValidationOutcome.VALID` alone as analytical eligibility | High | Pure 5-gate `evaluate_analytical_eligibility()` evaluator |
| `S2.5-R-08` | Duplicating validation logic that disagrees with `ohlcv.py` | Medium | Shared documented rules; test both paths on overlapping valid/invalid fixtures |
