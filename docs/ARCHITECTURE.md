# Architecture

Spot-On uses React, FastAPI, PostgreSQL, and a separate worker that polls the same transaction-backed queue. Local development uses Vite as the same-origin API proxy. The private release uses nginx for both static assets and API routing.

```mermaid
flowchart LR
    Browser -->|same-origin JSON| Gateway[Vite or nginx]
    Gateway --> Static[React]
    Gateway --> API[FastAPI routers]
    API --> Domains[Accounts, periods, check-ins, care, privacy]
    Domains --> Algorithms[Pure forecast and safety functions]
    Domains --> DB[(PostgreSQL)]
    Alembic -->|one-shot migrations| DB
    Worker -->|claim, recheck, accept| DB
    Worker --> Mail[Fake local mailbox]
    CI --> TestDB[(Disposable PostgreSQL)]
```

- `backend/app/modules/` groups domain operations and owner-scoped queries. SQLAlchemy sessions provide transaction boundaries. Alembic versions schema and seed data.
- `backend/app/algorithms/` contains deterministic functions and the walk-forward evaluator. `app/safety/` precedes `app/knowledge/` recommendation ranking.
- `backend/app/workers/` handles fake email capture, lease processing, retries, and local simulation.
- `frontend/src/pages/` contains the accessible application routes. TanStack Query keeps private data in process memory and clears it on session changes. Vite builds the static bundle, and Recharts loads on demand on the insights page.
- `compose.yaml` runs development and an isolated test database. `compose.release.yaml` adds a static gateway and keeps PostgreSQL and FastAPI on an internal network.

The account row serializes period validation, forecast refreshes, and reminder scheduling. Daily log upserts and feedback writes are account-scoped. User-local calendar dates are SQL dates. Event times are UTC. Account deletion cascades through owned tables.
