# Deployment and operations

## Run a private academic release locally

The [development runbook](../README.md) uses Vite and a disposable test database. The release Compose file builds static assets into a non-root nginx container and serves the API and SPA on one origin. PostgreSQL and Uvicorn stay on the private Compose network. The release gateway binds only to loopback by default.

```powershell
docker compose -f compose.release.yaml up --build --wait
```

Use `http://127.0.0.1:8080`. If changing the port, set `SPOT_ON_RELEASE_PORT` and `SPOT_ON_APP_ORIGIN` to the matching origin. Fake email and synthetic demonstration remain available on this private instance. Keep the development and release Compose projects separate.

## HTTPS and environment outside loopback

Before any shared deployment, obtain explicit approval for the host and audience and satisfy the release gates below. Terminate HTTPS at a reverse proxy with a certificate trusted by the audience. Preserve the Host header and set HSTS at the TLS proxy. Configure `SPOT_ON_APP_ORIGIN` to the exact HTTPS origin and set `SPOT_ON_SECURE_COOKIES=true`. Keep the nginx and API ports off the public network.

Store credentials in the platform secret manager. Provide a private PostgreSQL URL for the application role via `SPOT_ON_COMPOSE_DATABASE_URL`. For a split-role deployment, also provide `SPOT_ON_MIGRATION_DATABASE_URL` for an owner with schema-change permissions. Only the migration process needs schema ownership. Grant the runtime role read/write privileges on the product tables and required sequences, and set default privileges for newly created objects. Use encrypted storage and backups and configure PostgreSQL TLS when it crosses a network boundary.

Run `alembic upgrade head` once per release before replacing application or worker processes. Use a compatibility-tested previous application image for a rollback. For a schema rollback, restore a verified backup to a separate private database and verify row counts and revision before switching traffic. Schema downgrades that drop columns or tables require explicit approval.

## Backup and restore rehearsal

Use these commands only on the synthetic private release. The `-f` inside the container avoids piping a binary dump through Windows PowerShell. Set retention and operator access before using these instructions with any approved shared environment.

```powershell
docker compose -f compose.release.yaml exec -T db pg_dump -U spot_on -d spot_on -Fc -f /tmp/spot-on-rehearsal.dump
docker compose -f compose.release.yaml exec -T db createdb -U spot_on spot_on_restore_check
docker compose -f compose.release.yaml exec -T db pg_restore -U spot_on -d spot_on_restore_check --exit-on-error /tmp/spot-on-rehearsal.dump
docker compose -f compose.release.yaml exec -T db psql -U spot_on -d spot_on_restore_check -c "SELECT version_num FROM alembic_version; SELECT count(*) FROM users; SELECT count(*) FROM periods;"
```

Use a fresh restore database name on subsequent rehearsals. The operational owner explicitly authorizes disposal of any retained backup or environment when it is no longer needed.

## Worker and service checks

Check `/api/v1/health/live` for process liveness and `/api/v1/health/ready` for database connectivity. Compose also checks the same-origin route through the gateway. Check that the worker restarts after a process exit and monitor counts of pending, failed, and unknown jobs, the age of the oldest due job, and database availability. Route only aggregate counts and error codes to monitoring. Development and the private release capture email locally. Provider acceptance states are kept separate from confirmed delivery.

## Actions that need the project owner's involvement

- For hosted CI, choose a GitHub remote for the local Spot-On repository and enable required checks.
- For a shared database or paid hosting, approve the provider and audience, provision the database and least-privilege credentials, and pass them through the hosting secret manager. The local prototype and its tests use Compose without extra connectivity.
- For real email, approve the provider and retention terms and verify the sender domain. Add a reviewed provider adapter with idempotency or outcome reconciliation. Configure sender authentication before using real email.
- Public release requires independent clinical review, privacy and legal assessment for intended markets, clinically appropriate validation, security and restore checks, retention and incident processes, and explicit deployment approval.
