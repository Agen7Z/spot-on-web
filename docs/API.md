# API

All endpoints use JSON under `/api/v1`. Get full schemas from development OpenAPI at `/openapi.json`, with the interactive explorer at `/docs` on the direct API port.

| Area | Operations |
| --- | --- |
| Health | `GET /health/live`, `GET /health/ready` |
| Accounts | `POST /auth/register`, `/auth/verify-email`, `/auth/login`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/revoke-others`, `/auth/demo` and `GET /auth/session` |
| Classroom sign-in | `GET /auth/methods`, `GET /auth/google/start`, and `GET /auth/google/callback` |
| Profile and consent | `GET/PATCH /users/me`, `GET/PATCH /users/me/preferences`, `POST /users/me/onboarding` |
| Periods | `GET/POST /periods`, `GET/PATCH/DELETE /periods/{id}` |
| Cycle views | `GET /cycles/current`, `/cycles/prediction`, `/cycles/history`, `/cycles/analysis`, `/dashboard`, `/insights` |
| Check-ins | `GET /symptoms`, `GET /daily-logs`, `GET/PUT/DELETE /daily-logs/{date}` |
| Wellness | `GET /recommendations/today`, `GET /recommendations/phases/{phase}`, `POST /recommendations/feedback` |
| Reminders | `GET/PATCH /notifications/settings`, `POST /notifications/unsubscribe` |
| Privacy | `GET /privacy/consents`, `GET /privacy/export`, `POST /privacy/revoke-tracking`, `DELETE /privacy/account` |

Cookie-based sessions are bootstrapped at `/auth/session`. Use its `csrf_token` in the `X-CSRF-Token` header for authenticated writes. Mutations check the configured origin. Verification accepts the email code as `token` and the pending registration password as `password`. Recovery returns a generic response regardless of account existence. Demo registration exists in local and test modes.

List endpoints return `items` and nullable `next_offset`. Date range filters include their endpoints. Dates are ISO 8601 local dates, and event timestamps are offset-aware. Use the returned revision when editing a period or check-in. Period deletion accepts an `If-Match` revision. Another account's records return `404`.

Onboarding accepts up to three `previous_periods` in one transaction. A period with `end_unknown: true` records only its historical start. A period without an end date or the unknown-end flag is ongoing.

The error shape is `{code,message,request_id}`. Responses include `X-Request-ID`, `Cache-Control: no-store`, and `X-Content-Type-Options: nosniff`. Validation failures omit submitted values. The authentication rate limiter returns `429`. Use `GET /privacy/export` soon after sign-in or reauthenticate before exporting. Tokens, credential hashes, fake mailbox bodies, and private session metadata are excluded from export.
