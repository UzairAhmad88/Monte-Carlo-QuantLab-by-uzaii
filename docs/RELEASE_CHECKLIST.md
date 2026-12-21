# Release Checklist

Copy this list into the release record for each release (R0, R1, R2, and every later version). Every box needs
evidence (a link or command output). "N/A" requires a reason.

## Code & build
- [ ] Clean clone builds from lock files (`uv sync`, `npm ci`); CI green on the release commit
- [ ] Version bumped; CHANGELOG updated; git tag created
- [ ] ruff, mypy, ESLint, TypeScript checks clean

## Testing & validation
- [ ] Full regression suite passes; no skipped tests without a linked issue
- [ ] Benchmark tests pass (MODEL_VALIDATION §3)
- [ ] Every user-visible model is `benchmarked` or `validated`, and its status is displayed
- [ ] Playwright end-to-end flows pass for all released areas; accessibility checks pass
- [ ] Performance benchmarks recorded and within PRD targets

## Data & licensing (ADR-008)
- [ ] Every displayed data source has a recorded licence permitting that use
- [ ] Attribution shown where required (e.g. Twelve Data)
- [ ] Exports filtered by licence
- [ ] No synthetic data labelled as market data

## Security
- [ ] No critical/high dependency advisories open
- [ ] Secret scan clean; production secrets in a secret manager
- [ ] AuthN/AuthZ and isolation tests pass (from R1)
- [ ] Rate limits and job resource limits active
- [ ] Security headers, TLS, CORS restricted to production origins

## Operations
- [ ] Database migrations applied and reversible (tested downgrade or documented forward-fix)
- [ ] Backup taken and restore tested within the last 30 days
- [ ] Monitoring, alerting and error reporting live
- [ ] Runbook updated; rollback plan documented

## Product & legal
- [ ] Disclaimers present ("research software, not investment advice")
- [ ] Terms of service and privacy policy reviewed (from R1)
- [ ] Documentation matches released behaviour
