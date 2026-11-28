# Threat model

Spot-On handles intimate health information. This academic build uses synthetic data. Boundaries include browser to API, API to PostgreSQL, worker to mailbox, and operator access to infrastructure.

| Threat | Local mitigation |
| --- | --- |
| Cross-account access | The server derives the owner from the authenticated session. Queries filter by owner before returning private records. Tests cover period and check-in access, export, and deletion. |
| Password theft or abuse | Argon2id verifies passwords. Fixed-window PostgreSQL rate buckets scope auth attempts by IP and, where available, account. Auth tokens are high entropy, stored as digests, purpose-specific, and single use. Fake mail is only available from a trusted local shell. |
| Session theft and CSRF | Opaque 256-bit sessions use HttpOnly, SameSite cookies, absolute and idle expiry, and rotation. Writes require exact origin and a session CSRF value. Secure cookies are enabled in production or by the HTTPS setting. |
| Cache, XSS, and secret exposure | APIs return no-store headers. Input is bounded and parameterized. React renders journal notes as text. nginx applies a CSP and suppresses access logs. Error responses exclude payloads and credentials. Query data stays in memory and is cleared at session change. |
| Stale and duplicate email | Schedule changes and consent cancellation share the account transaction. Claimed jobs are revalidated. The fake delivery writes its receipt and outbox message atomically. |
| Retention and operator misuse | Account deletion removes owned records, tokens, jobs, and captured mail in one transaction. Export and deletion are authenticated. The fake mailbox command selects a synthetic address. Backups remain under operator retention and access control. |
| Network exposure | The dev stack exposes loopback ports. The release stack exposes only its loopback gateway and keeps the database and API private. |

The private gateway shares a rate-limit IP across requests. A hosted rollout needs a reviewed trusted-proxy and rate-limit configuration, secure secret management, TLS, encrypted disk and backups, tested recovery, and a revised incident response and access policy. External-provider email and public hosting require the release gates in the master specification.
