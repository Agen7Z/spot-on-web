# Progress and test evidence

## 28 November 2026

All eight implementation phases following the foundation are verified locally for the synthetic academic prototype. The project has its own local Git repository. Hosted GitHub Actions and public deployment remain separate.

| Verification | Result |
| --- | --- |
| `uv sync --locked`, Ruff lint and format, `python -m pytest` via uv | Passed. 22 backend tests ran against Python 3.13 and disposable PostgreSQL. Alembic upgraded a fresh database through `0008_audit`, and `alembic check` reported no schema drift. |
| `npm ci`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build` | Passed. Three Vitest tests ran. The locked build also passed in Node 24 on Linux. The chart bundle loads on demand. |
| `npx playwright test` | Ten Chromium tests passed across desktop and mobile. Covered signup and fake verification, onboarding, period CRUD, check-in and care safety, reminders, export and deletion, keyboard retry, and the database-backed proxy. Automated WCAG A and AA checks found no violations on the audited landing, dashboard, calendar, and check-in screens. |
| `uv audit --locked` and `npm audit --audit-level=high` | Neither audit reported known vulnerabilities at verification time. |
| `uv run --locked python -m app.algorithms.evaluate` | Completed the walk-forward comparison. See the [synthetic results](ALGORITHMS.md). |
| `docker compose up --build --wait` | Passed on newly created PostgreSQL storage. Alembic completed and API, worker, and frontend started. |
| `docker compose -f compose.release.yaml up --build --wait` | Passed in an isolated loopback project with a fresh PostgreSQL volume. The gateway served SPA deep links, proxied readiness, and set CSP. |
| Reminder and outage rehearsal | Captured one quiet fake reminder. Restarted the worker, logged a new period, and confirmed the stale job stayed cancelled. Stopping PostgreSQL gave readiness `503` with liveness still healthy. Readiness recovered after restart. |
| Backup and restore rehearsal | A synthetic backup restored to a separate database. Alembic revision `0008_audit`, one account, eight periods, and one fake message matched the source. |
| Local authenticated HTTP workload | 30 measured requests per operation after warmup. p95 was 17.6 ms list, 25.6 ms create, 27.5 ms edit, and 25.7 ms delete on the Windows Docker Desktop loopback release. These figures describe one small synthetic test. |
| Screenshots | Captured and visually inspected the synthetic journal. See the [academic report](ACADEMIC_REPORT.md). |

The initial combined backend run hit shared test rate buckets. The tests now use independent client identities and exercise the actual rate limiter. Two browser tests first timed out on an ambiguous select label. The check-in fields now have explicit accessible names. The original foundation runs found local port conflicts and now default to API ports 18000 and 18001.

Verification is local to this workstation and Docker environment. No hosted GitHub run, second-machine rehearsal, real email delivery, public deployment, clinical review, or public-market privacy assessment was performed.

## Release boundary

The local academic demo runs with generated credentials and fake email. See [deployment and operations](DEPLOYMENT.md) for private release setup, owner-controlled integrations, and the public release gates.

## Render classroom and account verification

The [Render deployment guide](RENDER.md) covers the invite list and owner setup for Google sign-in or emailed codes. Classroom mode uses HTTPS cookies and requires invited addresses for sign-in.

- PostgreSQL and Python verification passed 25 tests. The Google test substitutes a locally signed ID token for Google's response and exercises Authlib's real state, nonce, and signature checks. The Resend test substitutes the sending HTTP endpoint and confirms code verification without fake mailbox storage.
- Desktop and mobile Chromium verification passed ten tests. Signup and onboarding now include three historical start dates with unknown ends and produce a forecast from two intervals. Lint, type checks, three frontend unit tests, and the Linux Docker build passed.
- The Render image started successfully in a loopback container using disposable PostgreSQL and a plain `postgresql://` URL. Startup migrations, database readiness, the SPA deep link, and HTTPS response headers were checked.
- Cloud provisioning, a live Google login, and inbox delivery remain to be verified with the project's Render service and provider credentials.

### Public Google demo

Added opt-in public Google access for a sample-only journal. The classroom invite list remains the default. Local verification passed 26 backend tests and 12 Chromium tests, including account creation for an unlisted Google identity, blocked edits, and the desktop and mobile Google button. The live Google flow still needs a browser check on the deployed service.

The public home prompts for three period starts and shows the forecast as soon as those dates are saved to the in-memory log. Log entries remain available while navigating the app in the same tab. New starts and start-date corrections recalculate the forecast. A period can be marked ended by recording its actual end date. Private classroom users also see their editable period history in the log.

Verified with 26 backend, seven frontend unit, and 14 Chromium tests. Desktop and mobile tests cover setup, an ongoing period, recording its end date, rejection of overlapping dates, recalculation after editing, and clearing on reload. They also verify that the public log and forecast make no API or browser storage writes.

### Journal interface and public workflow refinement

The responsive landing page, three-date setup, forecast, and period log share a visual design. The public calendar and insights use the same in-tab log. Visitors can download and restore a period-log file locally, and signed-in visitors can sign out from Privacy on mobile. The server can start with the public flag enabled while Google credentials are pending.

Local verification passed 27 backend tests, seven frontend unit tests, and 14 desktop and mobile Chromium tests, including automated accessibility checks. The browser tests cover the full three-date workflow, edits updating the forecast, calendar and insights, local file restoration, sign-out, and the absence of date requests or browser storage during tracking. See the [Render guide](RENDER.md) for the remaining live OAuth check.

The Render Docker image built and started against disposable PostgreSQL with public mode enabled and Google credentials absent. The readiness endpoint, authentication methods, and a direct request to the Forecast route all passed.

Desktop and mobile screenshots use synthetic dates. [Landing page](screenshots/public-landing.webp) · [Forecast](screenshots/public-forecast.webp) · [Mobile period log](screenshots/public-log-mobile.webp)

The original [landing artwork](../frontend/src/assets/journal-cover.webp) was created with the built-in image generation tool and converted to WebP. Generation prompt:

> Photorealistic editorial still life for Spot-On, a modern cycle journal. Square crop, independent wellness magazine photography. An open blank notebook with warm ivory paper lies diagonally on a plum linen cloth on a softly textured cream plaster surface; a single blush anthurium with a curved stem and a small stainless steel pen are sculptural accents. Directional late afternoon window light and delicately defined shadows. Deep aubergine, muted rose, soft peach highlights. Contemporary, tactile, believable film texture. Clearly visible notebook, carefully framed for a premium website. No writing, letters, logos, hands, medical objects, or screenshots.
