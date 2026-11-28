# Spot-On

**Understand your cycle. Prepare for your needs.**

Spot-On is a local academic prototype for adults. It records bleeding and symptoms, shows estimated period windows and their uncertainty, presents safety-first care guidance, and simulates opt-in reminders. Use synthetic records. The estimates and medical content require review before public release.

## Start locally

Install Docker Desktop or Docker with the Compose plugin. From this directory, prepare `.env` once. On this workspace a local configuration may already exist.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build --wait
```

If you copied the template manually, change `POSTGRES_PASSWORD` before using shared environments and match both development database URLs in `.env`. The placeholders are for an isolated local demo. Use a URL-safe password or URL-encode it in the URLs.

Open [Spot-On](http://127.0.0.1:5173) and select **Try synthetic demo**. Each demo opens a fresh, independent journal with seven earlier periods and a sample check-in. Use [local setup](http://127.0.0.1:5173/setup) to check the API connection. [API documentation](http://127.0.0.1:18000/docs) is available directly on the local API port. The frontend uses the same-origin proxy.

Compose starts PostgreSQL, applies Alembic, then starts the API, worker, and frontend. If a web port is occupied, set `SPOT_ON_API_PORT` or `SPOT_ON_FRONTEND_PORT` in `.env`. Use `docker compose down` to stop the stack and preserve its database volume.

## Accounts and fake mail

Registration, recovery, and reminders use a local fake mailbox. Use a fictional address such as `journal@example.com`. Read its messages from the trusted local terminal and use the code in the browser.

```powershell
docker compose exec -T api python -m app.workers.mailbox journal@example.com
```

Verification uses the email code and the password used during registration. In the tracker, **Settings** controls context, dietary exclusions, and reminder consent. **Privacy** supports consent history, export, withdrawal, and account deletion. Export for ordinary accounts requires a recent sign-in. Demo deletion asks you to type `DELETE DEMO`.

To demonstrate delivery, enable reminders for an eligible estimate, export the account's reminder metadata, and pass the job's UTC scheduled timestamp to the fake worker. Replace the example timestamp with the exported one.

```powershell
docker compose exec -T worker python -m app.workers.reminders --once --at 2026-12-12T03:15:00+00:00
docker compose exec -T api python -m app.workers.mailbox journal@example.com
```

The mailbox only displays messages for the address you select. A simulated time processes all pending jobs due at that time in the current demo database. Keep simulations on a disposable local instance.

## Develop and test from source

Install Python 3.13, [uv](https://docs.astral.sh/uv/getting-started/installation/), and Node.js 24. Run the following from the project directory in PowerShell.

```powershell
docker compose --profile test up -d --wait db-test
$env:SPOT_ON_TEST_DATABASE_URL = 'postgresql+psycopg://spot_on_test:local-test-only@127.0.0.1:5433/spot_on_test'

Push-Location backend
uv sync --locked
uv run --locked python -m ruff check .
uv run --locked python -m ruff format --check .
uv run --locked python -m pytest
Pop-Location

Push-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium
npx.cmd playwright test
Pop-Location

docker compose --profile test stop db-test
```

Set the test URL to the configured `POSTGRES_TEST_PORT` if you changed it. Pytest upgrades the disposable database to Alembic head. On a Linux CI runner install Chromium system libraries with `npx playwright install --with-deps chromium`. Use `npm` and `npx` in POSIX shells. Playwright owns ports 18001 and 4173 by default, with overrides `SPOT_ON_BROWSER_TEST_API_PORT` and `SPOT_ON_BROWSER_TEST_FRONTEND_PORT`.

For hot reload, start only PostgreSQL with `docker compose up -d --wait db`. From `backend`, run `uv sync --locked`, `uv run --locked alembic upgrade head`, and `uv run --locked uvicorn app.main:app --port 18000 --reload --no-access-log`. In another terminal, from `frontend`, run `npm.cmd ci` and `npm.cmd run dev`. You can start the worker with `uv run --locked python -m app.workers.reminders` from `backend`.

## Documentation

- [Academic proposal, design and demonstration](docs/ACADEMIC_REPORT.md)
- [Roadmap and current verification](docs/ROADMAP.md#spot-on-implementation-roadmap) and [test evidence](docs/PROGRESS.md)
- [Architecture](docs/ARCHITECTURE.md), [API](docs/API.md), and [decisions](docs/DECISIONS.md)
- [Algorithms and benchmark](docs/ALGORITHMS.md), [threat model](docs/SECURITY.md), and [medical scope](docs/MEDICAL_SAFETY.md)
- [Private release and deployment gates](docs/DEPLOYMENT.md)
- [Render classroom deployment and account verification](docs/RENDER.md)
