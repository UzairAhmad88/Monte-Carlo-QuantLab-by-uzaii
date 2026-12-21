# Security Architecture

Extends `docs/SECURITY_POLICY.md` with the structural placement this review's Task H requires. **No claim of
regulatory compliance or legal approval is made anywhere in this document**, consistent with that policy's own
framing and this step's explicit restriction.

## 1. Current state (verified, not assumed)

Confirmed by the Step 0.1 audit: **no authentication, no authorization, hard-coded CORS ignoring its own
`CORS_ORIGINS` config variable, and an insecure default secret key used unconditionally.** This review's
recommendations below are what closes those findings in Phase 1/13, not a description of a safeguard that
already exists.

## 2. Secret management

Environment variables / secret manager (already the stated policy, `docs/SECURITY_POLICY.md §2`), with one
architectural addition this review makes concrete: **configuration loading must fail fast (refuse to start) if
an insecure default (e.g., the current `"development-only-change-me"` secret) is still in effect while
`app_env != development`** — a check at application startup, not merely a documentation reminder, because
the current scaffold demonstrates exactly the failure mode this guards against (the insecure default is used
unconditionally today, per the audit).

## 3. Authentication and authorization placement

Per `API_ARCHITECTURE.md §5`: authentication at the API layer (one implementation, every route);
authorization in Application Services (per-use-case ownership/role checks). **Where in the stack a check
lives is itself a security property**: a check implemented inline in a route handler is easy to forget to add
to the *next* route; a check implemented as a dependency/decorator applied uniformly, or enforced by the
service layer's own data-access pattern (e.g., every repository query is automatically scoped to the calling
user's id), is much harder to accidentally omit. This review recommends the latter pattern explicitly, over
"remember to check ownership in each handler."

## 4. Dataset ownership and user isolation

Every dataset, portfolio, and run record carries an owning `user_id` (already implied by
`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §3`'s ER diagram). The repository layer's query methods take the
requesting user's id as a mandatory parameter and scope every query by it — **there is no "get dataset by id
alone" repository method**, specifically to make the Step 0.1-adjacent risk of accidentally returning another
user's data structurally hard to write, not merely something a code reviewer must catch.

## 5. Upload validation (ties to `docs/market-data/CANONICAL_DATA_MODEL.md §6`)

A CSV upload is treated as untrusted input at two layers: (a) file-level — size cap, MIME/extension check,
streaming parse rather than loading an arbitrarily large file fully into memory before validation; (b)
content-level — the full `docs/market-data/DATA_QUALITY_SPECIFICATION.md` check set applies identically to
uploaded data, with no reduced validation path for uploads (already specified there; restated here as a
security-architecture concern because an unvalidated upload is also an injection/resource-exhaustion surface,
not only a data-quality one).

## 6. API abuse prevention and simulation resource exhaustion

Two distinct mechanisms, kept distinct (per `API_ARCHITECTURE.md §8`): rate limiting (request frequency, API
layer) and resource limits (a single request's compute cost, checked in Application Services before job
submission, per `SIMULATION_EXECUTION_ARCHITECTURE.md §4`). Both are **required before Phase 13** (any
non-owner external exposure); neither is needed for the owner-only MVP/R0 stage, where the only "attacker" is
the owner's own mistaken input, which the resource-limit check still protects against regardless of intent.

## 7. Data retention, audit logging, encryption, observability

- **Retention**: a documented policy is an explicit open item, not set by this architecture review (per
  `docs/product/COMMERCIAL_STRATEGY.md §7`, which already flags this as an owner/legal decision) — the
  architecture's job is only to make retention *enforceable* once a period is decided (e.g., a scheduled
  deletion job keyed off `retrieved_at`/`created_at`), which this review notes as the mechanism without
  presupposing the number.
- **Audit logging**: append-only table with no `UPDATE`/`DELETE` grant (`DATABASE_AND_PERSISTENCE_
  ARCHITECTURE.md §4`), populated by Application Services at every security-relevant and data-access event
  (`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-093`), never by the engine or by a route handler
  directly (keeping the "who logged this" surface small and consistent).
- **Encryption**: BYO vendor API keys (if built, V2 per `docs/product/MVP_SCOPE.md`), encrypted at rest with a
  key-management approach appropriate to the hosting environment chosen at Phase 15 — not specified further
  here, since no BYO-key feature is in scope before V2 and specifying a KMS now would be speculative.
- **Observability**: structured JSON logs (request id, user id, run id) and metrics in a standard,
  scrapeable format (e.g., Prometheus-compatible), per `docs/ARCHITECTURE.md §8` — confirmed, not changed; this
  review's addition is that log fields must **never** include a raw vendor payload or a secret value, which is
  a concrete, checkable rule (`docs/SECURITY_POLICY.md §1` already states the principle; this makes it a log-
  schema requirement).

## 8. Dependency security

`npm audit` / `pip-audit` in CI, blocking on critical/high findings before any release
(`docs/RELEASE_CHECKLIST.md`, already specified). The unused, vulnerable `plotly.js` dependency
(Step 0.1 audit finding F-05) is the concrete example this rule exists to catch — a dependency that is unused
*and* carries advisories is a pure liability with no offsetting benefit, which is exactly what this check is
for.

## 9. Licensing restrictions and data-redistribution boundaries — the commercial-display gate

This is the one security-adjacent boundary that is **not** primarily a technical vulnerability concern but a
contractual/licensing one, and it is deliberately placed in the architecture (not left as a documentation-only
policy) for that reason: `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §3`'s `availability` gate is
enforced at the **same layer** as dataset ownership checks (§4) — a request for a `pending_licence`
instrument's real data is rejected by the repository/service layer itself, structurally, not by a UI-level
"don't show the button" convention that a direct API call could bypass. This closes a real gap: a UI-only gate
would leave the API itself willing to serve unlicensed data to anyone who calls it directly.

## 10. What this review does not claim

No statement here constitutes legal or regulatory compliance advice (per `docs/product/COMMERCIAL_STRATEGY.md
§5`'s already-recorded open legal questions, unchanged by this document). This is an engineering architecture
for enforcing decisions the owner and counsel make elsewhere, not a substitute for making them.
