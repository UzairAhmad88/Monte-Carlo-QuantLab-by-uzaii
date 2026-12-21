# System Context and Component Architecture

Diagrams represent the **recommended** architecture (per `ARCHITECTURE_OVERVIEW.md`), not the currently
implemented system. Current implementation state is marked explicitly where relevant, sourced from
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`.

## 1. High-level system context (Diagram 1)

```mermaid
graph TB
    User["Researcher / Analyst<br/>(persona: see docs/product/TARGET_USERS_AND_PERSONAS.md)"]
    Owner["Platform Owner<br/>(dev/admin use)"]

    subgraph QuantLab["Monte Carlo QuantLab (proposed)"]
        Web["Web Application<br/>(React/TS/Vite)"]
        API["API Service<br/>(FastAPI)"]
        Worker["Compute Worker<br/>(simulation jobs)"]
        DB[("PostgreSQL")]
        Store[("Artifact / File Storage<br/>(large arrays, reports)")]
    end

    BinanceAPI["Binance Public API<br/>(dev/internal only — PROVIDER_RESEARCH.md §A)"]
    PSXVendor["Licensed PSX Vendor<br/>(not yet contracted — MVP_DATA_SOURCE_DECISION.md)"]
    XAUVendor["Licensed XAUUSD Vendor<br/>(not yet contracted)"]

    User -->|HTTPS| Web
    Owner -->|HTTPS, dev-only data visible| Web
    Web -->|REST, versioned| API
    API -->|submit/poll jobs| Worker
    API --> DB
    Worker --> DB
    Worker --> Store
    API --> Store

    API -.->|historical OHLCV, dev/internal only| BinanceAPI
    API -.->|"historical/EOD OHLCV<br/>(REQUIRES signed licence)"| PSXVendor
    API -.->|"OTC spot OHLCV<br/>(REQUIRES signed licence)"| XAUVendor

    classDef proposed fill:#eef,stroke:#446,stroke-dasharray: 3 3;
    class Web,API,Worker,DB,Store proposed;
```

**Current implementation state**: only a minimal `Web` (static shell, build currently fails) and `API`
(`/health`, static `/api/v1/instruments`) exist; `Worker`, `Store`, and every external data connection are
**not yet implemented** (confirmed in the Step 0.1 audit). The dashed lines to vendors are explicitly
**not-yet-contracted** per `docs/market-data/MVP_DATA_SOURCE_DECISION.md §1`.

## 2. Container/component architecture (Diagram 2)

```mermaid
graph TB
    subgraph Frontend["Web Application (proposed structure — FRONTEND_ARCHITECTURE.md)"]
        UI_Pages["Feature pages<br/>(market explorer, sim lab, pricing lab, portfolio lab, risk lab)"]
        UI_Client["Typed API client<br/>(generated from OpenAPI)"]
        UI_State["Server state: TanStack Query<br/>Local UI state: Zustand"]
    end

    subgraph API["API Service (FastAPI)"]
        Routes["Routers<br/>/api/v1/*"]
        Schemas["Pydantic request/response schemas"]
        Services["Application services<br/>(use-case orchestration, authz checks)"]
    end

    subgraph Engine["Quant Engine (packages/quantlab_engine)<br/>— no FastAPI/DB imports"]
        Primitives["RNG / distributions / mathematical primitives"]
        Processes["Stochastic processes (GBM, Euler)"]
        Pricing["Derivative pricing / Greeks"]
        RiskCalc["Portfolio & risk calculations"]
        Backtest["Backtesting"]
    end

    subgraph MarketData["Market Data Subsystem (packages/market_data)"]
        Adapters["Provider adapters<br/>(PROVIDER_ADAPTER_SPECIFICATION.md)"]
        Normalize["Normalization service"]
        Validate["Validation service<br/>(DATA_QUALITY_SPECIFICATION.md)"]
    end

    subgraph Persistence["Persistence (packages + apps/api/app/db)"]
        Repos["Repositories"]
        Models["SQLAlchemy models"]
    end

    subgraph JobSystem["Job Runner (proposed, ADR-009/ADR-017)"]
        JobAPI["JobRunner interface"]
        JobImpl["In-process pool (v1)<br/>/ Celery+Redis (v2, evidence-gated)"]
    end

    UI_Client --> Routes
    UI_State --> UI_Client
    UI_Pages --> UI_State
    Routes --> Schemas --> Services
    Services --> Primitives
    Services --> Processes
    Services --> Pricing
    Services --> RiskCalc
    Services --> Backtest
    Services --> Adapters
    Adapters --> Normalize --> Validate
    Services --> Repos --> Models
    Services --> JobAPI --> JobImpl
    JobImpl --> Processes
    Validate --> Repos

    classDef proposed fill:#eef,stroke:#446,stroke-dasharray: 3 3;
    class UI_Pages,UI_Client,UI_State,Routes,Schemas,Services,Primitives,Processes,Pricing,RiskCalc,Backtest,Adapters,Normalize,Validate,Repos,Models,JobAPI,JobImpl proposed;
```

**Current implementation state** (verified, Step 0.1 audit): `Routes` exists for 2 endpoints only; `Schemas`
has one model; `Services` is one `NotImplementedError` stub; `Engine` has four small functions, none wired to
`Services`; `MarketData` is an abstract interface with zero adapters; `Persistence` has an unused engine/session
factory with no models; `JobSystem` does not exist. **Every box in this diagram is proposed structure**, not a
description of code that exists today.

## 3. Component responsibilities (summary table)

| Component | Responsibility | Must NOT do |
|---|---|---|
| Web Application | Render UI, manage local/server state, call the API | Call the quant engine or a provider directly; contain pricing/risk formulas |
| API Service (Routes/Schemas) | Validate HTTP requests, shape responses, enforce versioning | Contain business logic or call NumPy/SciPy directly |
| Application Services | Orchestrate a use case (e.g., "run a simulation"): authz, calls into Engine/MarketData/Persistence/JobRunner, transaction boundaries | Import FastAPI or Starlette; own a mathematical formula itself |
| Quant Engine | Pure computation: given typed parameters and arrays (and, for randomness, an injected `Generator`), return typed results | Perform any I/O: no DB, no HTTP, no file access, no logging of business events (it may use standard logging only, per `QUANT_ENGINE_ARCHITECTURE.md §5`) |
| Market Data Adapters | Speak to one specific provider, return provider-native rows | Write to the database; decide commercial entitlement |
| Normalization/Validation | Transform provider-native rows into the canonical model; apply quality checks | Know which provider produced the row's *business* meaning beyond provenance fields — i.e., no provider-specific branching once normalized |
| Persistence (Repositories/Models) | CRUD and query the relational store | Contain business logic beyond basic invariants |
| Job Runner | Execute/queue/track long-running compute, enforce resource limits | Contain the mathematics itself — it calls the Engine, it is not the Engine |

This responsibility table is the basis for the dependency-direction enforcement decision in
`ARCHITECTURAL_DECISION_REGISTER.md ADR-014`.
