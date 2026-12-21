# API Architecture

Confirms and extends `docs/API_SPECIFICATION.md` (conventions already drafted in Phase 0) with the
system-architecture framing this review requires. No endpoint is implemented here.

## 1. Versioning

`/api/v1` prefix, already specified (`docs/API_SPECIFICATION.md §1`) and confirmed appropriate: a path-based
version is simpler to reason about than header-based versioning for a single-team project at this stage, and
it is trivially cacheable/debuggable (the version is visible in every log line and browser request).
**Confirmed, not changed.**

## 2. Request/response schemas and validation

Pydantic schemas at the route boundary (already the pattern for the one existing model,
`packages/shared_schemas/instruments.py`), confirmed as the right pattern: validation happens **once**, at the
edge, before anything reaches Application Services — the engine never re-validates HTTP-shaped input because
it never sees HTTP-shaped input at all (`QUANT_ENGINE_ARCHITECTURE.md §1`).

## 3. Error format

RFC 9457 `application/problem+json`, already specified (`docs/API_SPECIFICATION.md §1`), confirmed and
extended with one architectural rule: **every error category the engine or market-data layer can raise
(`QUANT_ENGINE_ARCHITECTURE.md §4`, `docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §6`) must map to
exactly one stable `type` URI**, maintained as an explicit mapping table at the API layer (not scattered
per-route) — so a client can reliably distinguish, e.g., `/problems/validation-error` from
`/problems/limit-exceeded` from `/problems/licence-restricted` regardless of which route raised it.

## 4. Pagination

Cursor-based, already specified (`docs/API_SPECIFICATION.md §1`), confirmed appropriate for the list endpoints
this platform actually needs (runs, datasets, reports) — offset-based pagination would be simpler to implement
but degrades under concurrent writes (a new run appearing mid-page-through shifts offsets); cursor-based
avoids that at negligible added complexity.

## 5. Authentication/authorization boundary

The API layer authenticates the request (who is calling) and Application Services authorize the specific
action (is this user allowed to do *this*, e.g., read *this* dataset) — kept as two distinct steps rather than
one, because authentication is a cross-cutting concern (one implementation, every route) while authorization
is use-case-specific (ownership rules differ between "read a dataset" and "invite a team member"). This
matches `docs/ARCHITECTURE.md §9` ("Security") at a principle level; this review makes the two-step split
explicit as an API-layer responsibility boundary.

## 6. Long-running operations / job status endpoints

Per `SIMULATION_EXECUTION_ARCHITECTURE.md §1/§2`: a job-submitting endpoint returns `202 Accepted` with a
`job_id` and a `Location` header pointing at a status endpoint (`GET /api/v1/jobs/{job_id}`), already specified
in `docs/API_SPECIFICATION.md §1`. This review adds: the status endpoint's response includes the job's current
state (`pending/running/completed/failed/cancelled`) and, while running, a progress fraction
(`SIMULATION_EXECUTION_ARCHITECTURE.md §3`) — a single endpoint serves both "is it done" and "how far along is
it," rather than two separate endpoints, since both are cheap reads of the same job-state row.

## 7. API documentation

FastAPI's built-in OpenAPI generation (already available via the existing `app = FastAPI(...)` instance,
confirmed in `apps/api/app/main.py`) is the correct, zero-additional-dependency choice — it requires no new
technology, directly satisfying Quality Requirement #10, and it is also what makes a generated, typed frontend
API client (`FRONTEND_ARCHITECTURE.md §3`) possible without hand-maintaining request/response types twice.

## 8. Rate limiting

Not needed at MVP/R0 scale (single owner-operated instance), but the **architectural placement** is decided
now so it is not an afterthought later: rate limiting belongs at the API layer, keyed by authenticated user (not
only IP, since IP-based limiting would be ineffective once authentication exists), and is a distinct mechanism
from the simulation resource limits in `SIMULATION_EXECUTION_ARCHITECTURE.md §4` (one throttles *request
frequency*, the other throttles *a single request's resource cost*) — they are complementary, not
interchangeable, and conflating them would under-protect against one or the other.

## 9. What this review does not change

No endpoint listed in `docs/API_SPECIFICATION.md §2` is added, removed, or renamed by this architecture
review; this document is purely the structural/conventions layer around those already-planned endpoints.
