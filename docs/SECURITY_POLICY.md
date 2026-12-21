# Security & Data Policy

Supersedes `SECURITY_AND_DATA_POLICY.md` (merged here in Phase 0 to avoid duplicate documents).

## 1. Current posture (Phase 0)

The application has **no authentication**. It must run only on localhost and must not be exposed to a network.

## 2. Baseline rules (apply now)

- Credentials live in environment variables or a secret manager; `.env` is never committed (already git-ignored).
- No secrets in source, logs, frontend bundles (`VITE_*` variables are public by definition), docs, test fixtures
  or error messages.
- All user input is untrusted: validated by Pydantic schemas with explicit bounds.
- Respect provider terms, exchange licensing and redistribution restrictions (ADR-008). Record attribution,
  retrieval timestamps and transformation lineage.
- Do not expose paid data through any endpoint beyond what its licence permits.
- Simulated results are research estimates, not forecasts or advice; the UI says so.

## 3. Controls by phase

| Control | Phase |
|---|---|
| Fail fast on insecure defaults outside development (`SECRET_KEY`, DB password); CORS origins from config (F-10, F-11) | 1 |
| Dependency audit (`pip-audit`, `npm audit`), secret scanning, SAST (ruff security rules / bandit) in CI | 1 |
| Input limits on simulation size, upload size and type (CSV only, size cap, streaming parse) | 2, 4 |
| Resource isolation for jobs (timeouts, memory caps, per-user concurrency) | 4, 9 |
| Rate limiting per user and IP | 9 |
| Authentication: Argon2id password hashing or external IdP (OIDC); secure, HttpOnly, SameSite cookies; CSRF protection; session rotation | 13 |
| Authorisation: RBAC (viewer, researcher, admin), ownership checks in the service layer, tenant isolation tests | 13 |
| Audit log of security-relevant and data-access events (append-only) | 13 |
| Encryption of stored vendor API keys (BYO model) | 13 |
| Data retention & deletion policy; backups with tested restore | 13, 15 |
| Security headers, TLS everywhere, CSP for the SPA | 13, 15 |
| Monitoring & alerting on auth failures, job abuse, error spikes | 15 |

## 4. Vulnerability handling

Critical/high dependency advisories block release. Known item: `plotly.js@2.35` (2 critical advisories in its
dependency tree, unused, to be removed in Phase 1: F-05).

## 5. Reporting

Until a public security contact exists, report issues privately to the project owner.
