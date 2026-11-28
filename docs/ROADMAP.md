# Spot-On implementation roadmap

The [master specification](../SPOT-ON_MASTER_SPEC.md) defines the full academic prototype. Each phase has its own verification gate. See [progress and test evidence](PROGRESS.md) for the current result.

| Phase | Scope | Gate | Status |
| --- | --- | --- | --- |
| 0 | Requirements, threat model, locked toolchains, Compose, FastAPI, Alembic, CI | Clean install, database migration, and CI commands pass | Verified locally |
| 1 | Accounts, verification and recovery, sessions, CSRF, consent, preferences | Account lifecycle and cross-account isolation pass | Verified locally |
| 2 | Period CRUD, spotting, history, dates, overlaps | PostgreSQL transaction, concurrency, and date tests pass | Verified locally |
| 3 | Forecasts, uncertainty, pattern insights, phase estimates | Deterministic vectors and synthetic baseline comparison pass | Verified locally |
| 4 | Daily logs, safety screening, versioned care content | Safety precedence and content filtering pass | Verified locally |
| 5 | Opt-in reminders, worker, queue, fake delivery | Simulated time, retries, cancellations, and claims pass | Verified locally |
| 6 | Connected application screens and accessible workflows | Production build and core desktop and mobile flows pass | Verified locally |
| 7 | Export, deletion, security, operations, accessibility, performance | Local checks pass on the synthetic environment | Verified locally |
| 8 | Local synthetic demo, academic materials, production runbook | Fresh-container demo reproduces the specified scenario | Verified locally |

Public deployment is blocked pending explicit approval and the clinical, privacy, security, validation, and operational gates in Section 18.
