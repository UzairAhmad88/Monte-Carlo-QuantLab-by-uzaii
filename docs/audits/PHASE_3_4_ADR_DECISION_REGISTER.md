# Phase 3–4 ADR Decision Register

**Notice:** None of the proposed decisions below are marked accepted. Owner approval is required before changing governance records.

| Decision | Status | Recommended Choice | Alternatives | Implications | Owner Approval Required |
|---|---|---|---|---|---|
| **ADR-012: Immutable Run Manifest** | Proposed | Canonical sorted JSON `ReproducibilityManifest` (`schema_version="1.0"`, `PCG64`, versions, config, correlation matrix) | Pickle/opaque blobs; unversioned dicts | Enables exact replay & future DB persistence without security risks of pickle | **YES** |
| **Chunk-Seed Determinism Policy** | Proposed | Per-chunk `SeedSequence(root_seed).spawn(n_chunks)[i]`; replay requires matching `(root_seed, n_paths, chunk_size)` | Per-path seeding (slower, chunk-invariant) | Fast vectorized chunks; must record `chunk_size` in manifest for exact replay | **YES** |
| **Fail-Closed Covariance / PSD Policy** | Proposed | Reject asymmetric, non-unit-diag, singular PSD, and indefinite matrices; zero silent jitter/clipping | Automatic diagonal jitter; Higham nearest-PD repair | Prevents hidden distortion of risk/correlations; repair remains explicit future opt-in | **YES** |
| **P / Q Measure Metadata Convention** | Proposed | Explicit `MeasureLabel` (`"P"`, `"Q"`, `"unspecified"`) metadata on `SimulationConfig`; never alters drift silently | Implicit drift assumptions; auto-rewriting drift | Prevents mislabeling real-world runs as risk-neutral; Phase 5 pricing must add explicit `r`/`q` inputs | **YES** |
