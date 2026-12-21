# Frontend Architecture

Extends `docs/ARCHITECTURE.md §7` with the structural detail this review's Task G requires. **Current
implementation state** (confirmed, Step 0.1 audit): a single static page (`App.tsx`), no routing, no feature
folders, TanStack Query and Zustand are declared dependencies but **imported nowhere**, and the production
build currently fails. Everything below is proposed structure for Phase 10, not a description of existing code.

## 1. Feature-based organization (recommended)

```
apps/web/src/
  app/                 # routing, top-level providers (QueryClient, theme)
  shared/
    api-client/        # generated OpenAPI client + typed hooks
    components/        # genuinely cross-feature UI (buttons, provenance badge, loading/error states)
    charts/            # ECharts wrapper components (ADR-011)
  features/
    market-explorer/
    data-workspace/
    simulation-lab/
    option-pricing-lab/
    portfolio-lab/
    risk-lab/
    reports/
    settings/
```

Recommended over a type-based layout (`components/`, `pages/`, `hooks/` as flat top-level folders) because the
product's own structure is naturally feature-shaped (`docs/product/PRODUCT_VISION.md §10`'s ten application
areas map almost one-to-one onto these folders) — a feature folder can be read, tested, and eventually removed
or rewritten as a unit, which matters for a single-developer project that will revisit one lab at a time, per
`docs/product/PRODUCT_ROADMAP.md`'s phase sequencing (simulation lab before risk lab, etc.).

## 2. Reusable components

Kept deliberately small in number at this stage: a provenance/freshness badge (used everywhere a data series
is shown, per `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-016/082`), a validation-status badge
(`docs/MODEL_VALIDATION.md §1`), a standard loading/error/empty-state trio, and chart wrapper components
(§5). **Not recommended at this stage**: a general-purpose design-system component library beyond what
shadcn/ui already provides out of the box (ADR, not yet numbered, implicitly already chosen per
`docs/ARCHITECTURE.md §7`) — building a bespoke component library before the product has more than a handful
of screens would be premature abstraction.

## 3. Data-fetching strategy

**TanStack Query for all server state** (already a declared dependency, currently unused — confirmed,
Step 0.1 audit): every API call goes through a typed hook generated from the OpenAPI schema
(`API_ARCHITECTURE.md §7`), giving caching, request de-duplication, and background refetch for free, which
matters specifically for the freshness-badge requirement (§1) — a dataset's freshness is naturally a
"refetch periodically" concern TanStack Query already models well, rather than something to hand-roll.

Job polling (`SIMULATION_EXECUTION_ARCHITECTURE.md §2`) uses TanStack Query's built-in polling
(`refetchInterval`) against the job-status endpoint, rather than a bespoke WebSocket/SSE layer — simpler, and
sufficient for the job durations this stage anticipates (seconds to low minutes, not a live tick stream).

## 4. State management

**Zustand for local UI state only** (already a declared dependency, currently unused): things TanStack Query
does not own — e.g., the in-progress state of a multi-step simulation-configuration form before submission, or
UI preferences (selected chart type). **Server data is never duplicated into Zustand** — this is the one hard
rule this review adds, to prevent the two state systems from drifting out of sync with each other, a common
failure mode when a project uses both without a clear split.

## 5. Forms, charts, visualization

- **Forms**: validated client-side with the same shape as the backend's Pydantic schema would produce (ideally
  derived from the OpenAPI schema, not hand-duplicated), so a parameter constraint (e.g., `strike > 0`) is
  defined once and surfaced consistently on both sides.
- **Charts**: Apache ECharts (ADR-011, already proposed), wrapped in a small number of typed components (path
  fan, terminal-distribution histogram, convergence plot, risk-contribution breakdown) that each correspond
  directly to a `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-079…084` requirement — charts are built
  to the product requirement, not added speculatively.

## 6. API integration

Via the generated, typed OpenAPI client (§3) exclusively — **no feature component calls `fetch` directly**,
unlike the current `App.tsx`'s raw `fetch` calls (confirmed, Step 0.1 audit) — centralizing the API boundary
is what makes the provenance/freshness/error-shape conventions (§1, `API_ARCHITECTURE.md §3`) consistent across
every feature rather than reimplemented per screen.

## 7. Loading, error, and empty states

Every data-fetching hook's three states (loading/error/empty) are handled by the same small set of shared
components (§2) — directly closing the Step 0.1 audit's finding that the current shell has "a text label"
as its only loading state and no error boundary. An error state specifically distinguishes a
`licence-restricted` problem (§`API_ARCHITECTURE.md §3`'s error-type mapping) from a generic failure, so a
user sees "this data isn't licensed yet" rather than a bare "something went wrong."

## 8. Responsive design and accessibility

Tailwind's responsive utilities (already the chosen approach per `docs/ARCHITECTURE.md §7`) for layout;
WCAG 2.2 AA as the explicit target for the MVP's core workflows
(`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-017`), checked with automated tooling (axe) in CI
(`TESTING_AND_VALIDATION_ARCHITECTURE.md §2`) rather than only manual review.

## 9. Financial data presentation conventions

Three conventions, each tied to a specific product requirement rather than a generic UI preference:
provenance/`data_kind`/freshness always visible next to the data it describes (`PRD-FR-016/082`); every Monte
Carlo number always shown with its SE/CI, never a bare point estimate (`PRD-FR-039`); currency always labelled
explicitly on every monetary value, with USDT rendered distinctly from USD (ADR-004) rather than both shown as
an unlabelled "$".

## 10. Why this avoids unnecessary complexity

No new frontend framework, no new build tool, no state-management library beyond the two already chosen
(TanStack Query, Zustand) is introduced. Routing uses React Router (already implied as a gap by
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §4`'s finding that none exists) — the minimal addition needed
to support the feature-folder structure (§1), not a heavier alternative (no meta-framework like Next.js is
proposed, since this is a client-rendered SPA talking to a separate API, not a server-rendered site).
