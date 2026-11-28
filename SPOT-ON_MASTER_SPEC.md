# SPOT-ON — Master Product Specification & Engineering Roadmap

**Version:** 1.0 | **Status:** Proposed implementation specification | **Audience:** Codex, developer, academic supervisor

## 0. Instructions to Codex

Act as a senior full-stack engineer, security engineer, QA engineer and technical mentor. Build Spot-On from an empty repository into a verified, deployable academic prototype. If a repository already exists, inspect its files, Git status and documentation before changing anything. Preserve unrelated work. This document defines the target, not a claim that features already exist.

- Work in the phase order in Section 17. Implement closely related tasks together; explain the concepts and important decisions in beginner-friendly language.
- Maintain `docs/ROADMAP.md` with pending/in-progress/verified/blocked statuses, `docs/DECISIONS.md` for architectural decisions, and `docs/PROGRESS.md` for the latest test evidence and next task.
- Do not mark a milestone complete without actually running its verification commands. Report commands, results, failures and unverified assumptions. Never invent test results.
- Use small, reviewable changes. Do not commit secrets, real health records, or destructive migrations. Ask before deploying publicly, spending money, using real patient data, or running irreversible commands.
- Use maintained compatible dependencies, verify their official documentation, pin reproducible versions and commit lockfiles. Do not assume a specific current package version.
- Do not invent medical facts, references, clinical validation, legal compliance, or accuracy figures. Seed only reviewed or clearly marked demonstration content. Public launch is blocked until medical and privacy review is complete.
- When ambiguous, choose the simplest safe implementation and document the decision. Do not add unrelated features, LLMs, microservices or paid services without approval.
- Use synthetic demo data only. Build the entire app so the developer can understand and reproduce it, not merely a visual mockup.

## 1. Product definition

**Name:** Spot-On
**Academic title:** Spot-On: An Intelligent Menstrual Cycle Tracking, Prediction and Personalized Wellness Recommendation System
**Tagline:** Understand your cycle. Prepare for your needs.

Spot-On is a privacy-first responsive web application for adults who menstruate. It records bleeding history and symptoms, estimates future period windows, identifies potentially unusual patterns, estimates cycle phases when appropriate, sends opt-in emails two or three days before the estimated next period, and presents evidence-informed personalized self-care, nutrition, activities, and dos and don'ts.

### Goals
- Reduce manual tracking and help users understand their personal patterns.
- Make uncertainty visible, especially for irregular cycles.
- Recommend safe, relevant self-care and appropriate escalation, not diagnosis or treatment.
- Demonstrate explainable algorithms, database design, automation, API development, testing and security for an academic project.

### Scope and non-goals
V1 targets adults 18+ with spontaneous menstrual cycles. Users may optionally declare hormonal contraception, pregnancy, postpartum/breastfeeding, or perimenopause; if declared, allow tracking but suppress or qualify predictions and phase-specific interpretations where inappropriate. Never infer these states from symptoms alone. Offer a tracking-only mode without requiring disclosure. No fertility planning, contraceptive claims, pregnancy diagnosis, PCOS/endometriosis diagnosis, medication dosing, AI chatbot, partner sharing, advertising, wearable integration or public community in V1. Do not offer a clinician portal or allow operators to browse users' health logs. A public clinical product is out of scope until independently reviewed.

## 2. Functional requirements

| ID | Requirement | Acceptance condition |
|---|---|---|
| FR-01 | Account creation, verification, login/logout, reset | Secure session and single-use recovery; cross-account isolation |
| FR-02 | Onboarding | Timezone, consent, optional usual cycle length, optional historical dates, tracking-only choice |
| FR-03 | Period tracking | Add/edit/delete start and optional end; open period supported; distinguish spotting; no overlapping episodes |
| FR-04 | Calendar | Clearly differentiate recorded bleeding, spotting and estimated windows; accessible text alternatives |
| FR-05 | Next period prediction | Point estimate and uncertainty window, history count, method/version, explanation or insufficient data |
| FR-06 | Irregularity insights | Display non-diagnostic pattern flags and contextual explanations; never label a disease |
| FR-07 | Four-phase guide | Menstrual, follicular, ovulatory, luteal estimates or uncertain; always explain overlap and limits |
| FR-08 | Daily check-in | Symptoms, per-symptom severity, optional flow/mood/sleep/notes; edit and delete |
| FR-09 | Recommendations | Symptom-driven safe care, foods, activity, dos/don'ts; source and review status |
| FR-10 | Safety | Urgent symptoms override ordinary self-care; clear escalation and local emergency guidance where verified |
| FR-11 | Email reminders | Explicit opt-in, choose 2 or 3 days or both, local send time, quiet default content, unsubscribe |
| FR-12 | Insights | Cycle length/duration, variability, symptom frequency, missing data and prediction accuracy where sufficient |
| FR-13 | Privacy | Consent controls, export, deletion, revoke sessions, transparent retention |
| FR-14 | Responsive UI | Mobile-first layouts, keyboard access, screen reader labels, contrast, loading/error/empty states |

## 3. Technology and architectural decisions

| Layer | Choice |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, accessible component library (e.g. shadcn/ui), React Router, TanStack Query, Recharts |
| Backend | Python 3.13 (verify compatibility), FastAPI, Pydantic, SQLAlchemy 2.x synchronous ORM, psycopg, Alembic |
| Database | PostgreSQL; local Docker Compose database and separate test database |
| Auth | Opaque cryptographically random server-side sessions, Argon2id via maintained library |
| Automation | Separate Python worker with PostgreSQL-backed job queue and periodic polling; no Redis required |
| Email | Provider adapter; fake/local email capture in development; Resend or equivalent in production after approval |
| Algorithms | Python standard library statistics and datetime initially; NumPy optional only if justified |
| Quality | pytest, Ruff, TypeScript checking, Vitest, Playwright, GitHub Actions |
| Deployment | Docker, HTTPS reverse proxy, managed PostgreSQL or secured private DB, separate worker |

Use a modular monolith, not microservices. Serve frontend and API under one origin in production to simplify cookie/CSRF/CORS security. Backend is authoritative for dates, predictions, and advice. Do not put private health records in browser localStorage, analytics SDKs or service-worker caches. PWA installability can be added after the web app is stable; offline health storage is not a V1 requirement.

```mermaid
flowchart TD
    U[User browser] -->|HTTPS| G[Same-origin reverse proxy]
    G --> F[React frontend]
    G --> A[FastAPI REST API]
    A --> M[Domain services]
    M --> P[Period and cycle algorithms]
    M --> R[Safety and recommendation engine]
    M --> D[(PostgreSQL)]
    W[Separate reminder worker] --> D
    W --> E[Email provider adapter]
```

### Backend boundaries
- Routers: authentication, validation, HTTP status and serialization.
- Services: business rules and transaction boundaries.
- Repositories: explicit owner-scoped database access; never commit independently of service transaction.
- Algorithms: pure functions with deterministic inputs, no network/DB access.
- Worker: claim due jobs, verify current consent and prediction, send and record outcomes.
- Knowledge base: versioned content and deterministic safety rules, separate from user records.

## 4. Repository layout

```text
spot-on/
  backend/
    app/
      main.py
      core/{config,security,errors,logging}.py
      db/{base,session}.py
      modules/
        auth/  users/  periods/  cycles/  symptoms/
        recommendations/  notifications/  analytics/  privacy/  dashboard/
      algorithms/{prediction,irregularity,phase,ranking}.py
      safety/{screening,escalation}.py
      knowledge/  workers/
    migrations/
    tests/{unit,integration,security,algorithms}/
    pyproject.toml
    Dockerfile
  frontend/
    src/{app,components,features,pages,lib,types}/
    tests/
    package.json
    Dockerfile
  docs/{ARCHITECTURE,ROADMAP,PROGRESS,DECISIONS,API,ALGORITHMS,SECURITY,MEDICAL_SAFETY,DEPLOYMENT}.md
  .github/workflows/ci.yml
  .env.example
  .gitignore
  compose.yaml
  README.md
```

Each domain module may contain `models.py`, `schemas.py`, `repository.py`, `service.py`, `router.py`; do not create empty layers merely for symmetry. Use absolute imports, type hints and concise docstrings for non-obvious logic.

## 5. Data architecture

Use UUID primary keys, UTC timestamptz for events and IANA timezone identifiers for users. Use DATE for user-local bleeding/check-in dates; never convert them blindly to UTC. Every private record has an ownership relationship, enforced at query and authorization layers. Prefer database constraints for invariants. Use migrations and transactional writes.

| Table | Main fields and constraints |
|---|---|
| users | id, normalized_email unique, password_hash, verified_at, created_at, status |
| user_profiles | user_id PK/FK, optional display_name, timezone, adult_confirmed, optional cycle_context, tracking_only |
| preferences | user_id PK/FK, optional usual_cycle_days, dietary preferences, allergy exclusions, reminders_enabled, reminder_offsets, local_send_time, email_detail_opt_in |
| sessions | id, user_id, token_hash unique, created_at, expires_at, last_seen_at, revoked_at |
| auth_tokens | id, user_id, purpose, token_hash, expires_at, used_at |
| periods | id, user_id, start_date, end_date nullable, created_at, updated_at; end >= start |
| daily_logs | id, user_id, local_date, flow (none/spotting/light/medium/heavy), mood optional, sleep optional, private notes optional; unique(user_id, local_date) |
| symptom_catalog | id, slug unique, display_name, description, active |
| symptom_logs | daily_log_id, symptom_id, severity 1–10, optional structured qualifiers; unique(daily_log_id,symptom_id) |
| cycle_predictions | id, user_id, anchor_period_id, algorithm_version, predicted_start, window_start/end, history_count, method, uncertainty_label, input_revision, created_at, superseded_at |
| recommendation_content | id, slug, version, category, title, body, source_url, reviewed_at, review_status, evidence_label, applicable_phases, contraindications, locale |
| recommendation_rules | id, content_id, symptom_id optional, eligibility conditions, priority |
| recommendation_feedback | id, user_id, content_id, helpful, created_at; no unnecessary health details |
| notification_jobs | id, user_id, prediction_id, offset_days, scheduled_at, status, idempotency_key unique, attempts, lease_until, next_attempt_at, provider_message_id, last_error_code |
| consent_records | id, user_id, purpose, policy_version, granted, created_at |
| audit_events | id, actor_user_id nullable, event_type, outcome, created_at; no health payloads |

Cycle lengths and insights are derived from periods; avoid redundant cycle tables unless measured performance requires them. Store prior prediction snapshots for backtesting only while the user account exists. Add indexes `(user_id,start_date)`, `(user_id,local_date)` and `(status,next_attempt_at,scheduled_at)`. Protect open/overlapping intervals with transactional per-user locking and a DB exclusion constraint where practical. End dates are inclusive; period duration = end-start+1. Reject future recorded dates. A new bleeding episode while an existing one is open requires resolving the earlier episode; do not silently invent an end date. Treat spotting separately unless the user explicitly marks it as a period. Never silently discard unusually long cycles.

```mermaid
erDiagram
 USERS ||--|| USER_PROFILES : has
 USERS ||--|| PREFERENCES : sets
 USERS ||--o{ SESSIONS : owns
 USERS ||--o{ PERIODS : records
 USERS ||--o{ DAILY_LOGS : records
 DAILY_LOGS ||--o{ SYMPTOM_LOGS : contains
 SYMPTOM_CATALOG ||--o{ SYMPTOM_LOGS : describes
 USERS ||--o{ CYCLE_PREDICTIONS : receives
 CYCLE_PREDICTIONS ||--o{ NOTIFICATION_JOBS : schedules
 USERS ||--o{ CONSENT_RECORDS : grants
 RECOMMENDATION_CONTENT ||--o{ RECOMMENDATION_RULES : defines
```

## 6. Algorithm A — Adaptive period forecasting

### Inputs and outputs
Input: sorted unique recorded period starts, confirmed continuity of history if known, optional usual length, tracking context, algorithm version. Output: estimate or unavailable reason, date window, method, count, uncertainty label, explanatory text. Use at most the last six usable inter-start intervals; more can be evaluated later. Missing history is not evidence that no bleeding occurred. Ask users to confirm suspected missing entries; retain them rather than deleting outliers automatically.

### Deterministic V1 baseline
1. Compute differences between consecutive starts in days. Reject nonpositive intervals as invalid records. Do not calculate from end dates.
2. If tracking-only or context unsuitable, return unavailable and no reminders based on prediction.
3. With zero completed intervals, optionally use a user-entered usual length if present and plausible; mark low data and use a broad illustrative window. Without usual length, return insufficient data.
4. With 1–2 intervals, use median; mark low data.
5. With >=3 intervals, compute median and median absolute deviation (MAD). If range exceeds 9 days (engineering heuristic, not medical cutoff), use median; otherwise use weighted moving average with chronological weights 1..n.
6. Round half-up to integer days explicitly. Estimate = last start + estimated days. Do not clamp observed cycles to an artificial normal range.
7. Initial uncertainty half-width = max(2, ceil(2 * 1.4826 * MAD)); at least 7 days for <=2 intervals or user-supplied baseline. For variable history also use at least ceil(range/2). Ensure lower offset >=1. This is a heuristic window, NOT a calibrated probability interval. If history is too incomplete/variable to provide useful dates, display uncertain and suppress automatic reminders unless user chooses a suitable custom reminder.
8. If the estimated window is in the past with no new log, show overdue relative to estimate and invite the user to update history; do not roll forecast forward by fabricated cycles.

Formula: weighted mean = sum(i * length_i)/sum(i), i starting at 1. MAD = median(abs(length_i - median(lengths))). Example [28,30,27,29,28,31] yields weighted mean 611/21 = 29.10 days (verify via tests), rounded 29. Use date arithmetic, not fixed month arithmetic.

Prediction labels: `insufficient_data`, `limited_history`, `variable_pattern`, `estimated`. Do not translate these into confidence percentages. Display why the estimate was generated. Recompute on relevant changes in a single transaction, supersede old forecasts, cancel stale jobs, and create new valid ones.

### Evaluation
Walk-forward backtesting with strictly earlier cycles as inputs. Compare weighted/median strategy against fixed 28 days and simple mean/median. Report MAE in days, median absolute error, window coverage and mean width, grouped by history size and variability. Synthetic tests demonstrate correctness only, not real-world accuracy. Do not train on or collect private external data without consent and appropriate governance.

## 7. Algorithm B — Irregularity and change detection

Compute count, mean, median, shortest, longest, range, sample standard deviation where n>=2, and changes from individual baseline. Separate `pattern_observation` from `medical_escalation`. Candidate flags: short/long interval, prolonged bleeding, unusually variable history, change from baseline, elapsed time beyond prediction. Thresholds must be age/context-aware and stored as versioned policy data reviewed by a qualified clinician. Do not hard-code a single definition of normal for all people. For academic demo only, illustrative thresholds such as <21 or >35 days, bleeding >7 days, or a >=90-day gap may be shown as unvalidated screening rules; do not ship them as clinical rules without source verification and review. Never classify pregnancy, PCOS, infertility or endometriosis. If a user reports a possible pregnancy, direct them to appropriate testing/medical care rather than using algorithm output as diagnosis.

## 8. Algorithm C — Four-phase estimation

- Menstrual: based on recorded active bleeding, not predicted bleeding.
- Follicular: starts biologically with menstruation; UI can present post-bleeding follicular guidance as a separate educational segment.
- Ovulatory: optional rough estimate using predicted next start minus about 14 days; not confirmation of ovulation. Do not show fertile-window or contraceptive guidance.
- Luteal: tentative interval after estimated ovulation and before next period.
- Uncertain: insufficient history, high variability, elapsed estimated window, or unsuitable tracking context. Do not force a phase. Actual ovulation and luteal length vary.

Return `phase`, `basis` (recorded/estimated/unknown), explanation and optional estimated dates. A user with an open period should see recorded menstrual phase. Never claim hormone levels or energy from date alone. General wellness guidance remains available regardless of phase.

## 9. Symptoms, safety and wellness knowledge base

Symptom catalog: cramps, pelvic pain, back pain, headache, bloating, fatigue, acne, breast tenderness, nausea, constipation, diarrhea, cravings, sleep changes, mood changes. Each symptom may have severity 1–10, optional duration and structured qualifiers. No symptom entry means unknown, not symptom-free. User may explicitly mark no symptoms. Collect only necessary data. Notes are optional and never sent to email providers.

### Safety first
Run a deterministic red-flag screen before ordinary recommendations. Ask structured questions only when relevant (e.g. sudden/severe pain, faintness, breathing difficulty, very heavy bleeding, possible pregnancy with severe pain, self-harm thoughts). If serious signs are present, show urgent care guidance prominently; do not hide it below wellness cards. Never imply the absence of flags proves safety. Severe/worsening/persistent symptoms or disruptive pain warrant professional assessment. Emergency wording must be localized only when numbers/resources are verified; otherwise direct to local emergency services. Do not generate medication dosages, supplement prescriptions, diagnosis, or personalized treatment.

### Knowledge content workflow
Each item must contain stable ID, version, category (food/activity/rest/self-care/precaution), applicable symptoms/phases, source URL, source date, review date, evidence summary, exclusions, status (`draft`, `reviewed`, `retired`). Prefer authoritative public resources (NHS, ACOG, WHO, national health authorities). Starter reference pages to verify before use: https://www.nhs.uk/conditions/period-pain/ ; https://www.nhs.uk/conditions/irregular-periods/ ; https://www.acog.org/womens-health/faqs/abnormal-uterine-bleeding . These are reference candidates, not a completed medical literature review. Demo content must be clearly marked; production blocks unreviewed content and requires clinician approval of safety rules.

### Four-phase content plan
| Phase | Food examples | Activities / dos | Precautions / don'ts |
|---|---|---|---|
| Menstrual | Lentils, beans, leafy greens, eggs if tolerated, vitamin C foods | Heat with skin protection, gentle walking if comfortable, hydration, regular meals, adequate rest | Do not ignore severe pain or heavy bleeding; avoid exercise that worsens symptoms |
| Follicular | Balanced protein, grains, fruits, vegetables, curd if tolerated | Comfortable exercise, regular sleep, meals | Avoid restrictive diets or overtraining; do not assume energy must increase |
| Ovulatory (estimated) | Beans, fish if preferred, vegetables, whole grains, nuts if safe | Comfortable activity, hydration, log unusual discomfort | Do not use phase estimates as contraception; do not ignore sudden severe pain |
| Luteal (estimated) | Oats, fruit, seeds, calcium-rich foods, satisfying balanced snacks | Sleep routine, relaxation, symptom-adjusted activity | Reduce caffeine/salt only if they worsen individual symptoms; avoid rigid dieting |

These are optional general wellness ideas, not scientifically established phase-specific nutritional requirements. All phases benefit from balanced nutrition and activity as tolerated. Offer Nepal-friendly alternatives such as dal, saag, chana, seasonal fruit and millet, with allergy and dietary filtering.

| Symptom | Candidate self-care (review before release) |
|---|---|
| Cramps/back pain | Warm compress, gentle movement, rest as needed |
| Bloating | Hydration, regular meals, identify individual triggers |
| Fatigue | Sleep, regular balanced meals, iron-containing foods; persistent fatigue merits evaluation |
| Headache | Rest, hydration, regular meals; concerning headache signs need assessment |
| Constipation | Fiber-containing foods, fluids, comfortable movement |
| Nausea | Small meals and fluids as tolerated |
| Mood/sleep changes | Relaxation, consistent sleep, social support; severe symptoms require escalation |

### Algorithm D — Recommendation ranking
1. Safety screening. 2. Retrieve eligible content. 3. Hard-filter allergens, exclusions, unsuitable context, unreviewed production content. 4. Rank remaining suggestions deterministically. 5. Deduplicate and diversify output by category; show explanation and source. If phase is uncertain, omit phase criterion and renormalize weights. Missing preferences do not exclude otherwise suitable content unless safety cannot be established.

Prototype score = 0.50 symptom match + 0.20 phase match + 0.20 reviewed evidence quality + 0.10 preference match. Components are normalized 0–1; document mapping, deterministic tie-break by stable content ID. Weights are engineering defaults, not clinical evidence. Safety flags never compete by score. No LLM-generated medical advice.

## 10. Algorithm E — Reminder scheduling and delivery

Default reminders disabled until explicit consent. User chooses 2 days, 3 days, or both, and preferred local time. Calculate local date from forecast point estimate minus offset, convert using zoneinfo to UTC; test daylight-saving gaps/ambiguity. Skip past-due jobs rather than unexpectedly sending a stale reminder. For uncertain patterns, show broader window and allow user to disable forecast-based messages. Suppress stale reminders when period starts, preference changes, account is deleted, or prediction is superseded.

Use a single periodic worker initially, with PostgreSQL atomic claim (`FOR UPDATE SKIP LOCKED`), bounded leases and idempotency key derived from user/prediction/offset/channel. Recheck consent and prediction immediately before send. Use provider idempotency where available; ambiguous network outcomes must be reconciled or marked unknown instead of blindly retrying. Exactly-once external delivery cannot be guaranteed by a DB transaction alone. Retry transient errors with bounded exponential backoff and jitter; permanent failures stop. Job states: pending, processing, accepted, failed, cancelled, unknown. Provider acceptance is not delivery; optionally verify signed webhook events for delivered/bounced status. Redact payloads from logs.

Default email: subject `Your Spot-On reminder`; body `You have a new reminder. Sign in to Spot-On to view it.` Detailed opt-in may include estimated window, not symptoms. No third-party tracking pixels, sensitive URLs, or full health logs. Provide easy opt-out link with scoped, expiring token and authenticated settings. Development uses fake mail provider or Mailpit; tests never send real email.

## 11. API contract

Prefix `/api/v1`. JSON with consistent error shape `{code,message,request_id,field_errors?}`; no stack traces or sensitive values. ISO 8601 dates and timestamps. Pagination (bounded limit/cursor or offset), ownership-scoped queries, appropriate 400/401/403/404/409/422/429 responses. Return 404 for another user's resource where appropriate. OpenAPI documents all endpoints; restrict production docs if required.

| Method | Path | Purpose |
|---|---|---|
| POST | /auth/register, /auth/verify-email, /auth/login, /auth/logout | Authentication |
| POST | /auth/forgot-password, /auth/reset-password | Recovery; generic responses |
| GET | /auth/session | Session bootstrap |
| GET/PATCH | /users/me, /users/me/preferences | Profile and settings |
| GET/POST | /periods | List/create periods |
| GET/PATCH/DELETE | /periods/{id} | Manage owned period |
| GET | /cycles/current, /cycles/prediction, /cycles/history, /cycles/analysis | Calculated insights |
| GET | /symptoms | Catalog |
| GET/PUT/DELETE | /daily-logs/{date} | Read/upsert/delete daily log with symptoms atomically |
| GET | /daily-logs | Date-range history |
| GET | /recommendations/today, /recommendations/phases/{phase} | Safe recommendations |
| POST | /recommendations/feedback | Helpful/not helpful |
| GET/PATCH | /notifications/settings | Reminder preferences |
| POST | /notifications/unsubscribe | Scoped opt-out |
| GET | /dashboard | Aggregated current view |
| GET | /privacy/export | Authenticated no-store JSON export |
| DELETE | /privacy/account | Reauthenticated deletion |
| GET | /health/live, /health/ready | Minimal operational status, no secrets |

Example forecast response:
```json
{"predicted_start":"2026-12-25","window_start":"2026-12-22","window_end":"2026-12-28","method":"weighted_mean","history_count":6,"uncertainty":"estimated","algorithm_version":"v1","is_clinically_validated":false,"explanation":"Based on six logged cycle intervals."}
```
Unavailable forecast uses null dates and explicit reason. Do not expose invented exact probabilities. API tests must exercise invalid dates, missing auth, cross-user IDs, stale writes, duplicate submissions and content filtering.

## 12. Frontend UX and visual design

Mobile-first premium wellness aesthetic; suggested palette blush #F8F0F4, rose #DB6686, lavender #B5A0D9, sage #8BBFA3, ink #302536. Use darker accessible text/button colors as needed to meet WCAG AA contrast; never rely on color alone. Typography Inter or system font. Neutral, nonjudgmental language; avoid pink-only gender assumptions. Desktop sidebar and mobile bottom navigation: Home, Calendar, Log, Care, Insights; settings accessible from profile.

| Screen | Required UI |
|---|---|
| Landing/auth | Product limits, privacy link, signup/login/reset |
| Onboarding | Timezone, consent, optional history, tracking context and reminder opt-in |
| Dashboard | Next estimated date/window, history count, current phase basis, log action, safety alerts and today's care |
| Calendar | Month navigation, observed vs predicted legend, period edit, spotting indicator |
| Period log | Start/end, open episode, validation, edit/delete confirmation |
| Daily check-in | Multi-select symptoms, individual severity, flow, mood, sleep, optional notes, explicit save |
| My cycle | Four-phase guide with estimated/unknown labels |
| Wellness | Symptom-based care cards, dos/don'ts, food/activity ideas, source links, safety priority |
| Insights | Cycle length chart, duration, variability, symptoms frequency, honest empty states |
| Settings | Timezone, dietary exclusions, notification consent/timing, security, tracking-only mode |
| Privacy | Export, delete account, policy and consent history |

Include skeletons, error recovery, keyboard controls, labels, reduced-motion support, responsive charts and textual data summaries. Use React Query for server state and invalidate relevant queries after mutations. Never display fabricated health values as if real. A separate demo route or seeded demo account must be clearly marked. Clear caches on logout and use `Cache-Control: no-store` for private API responses.

## 13. Security and privacy requirements

- Passwords: Argon2id with maintained implementation, reviewed parameters; rate-limited auth; generic reset/login responses; no plaintext credentials.
- Sessions: random >=256-bit token, hash stored server-side; Secure HttpOnly SameSite cookie, rotation on login, idle/absolute expiry and revocation; no bearer token in localStorage. CSRF token and origin checks for mutating requests.
- Authorization: owner-scoped repositories and service checks for every private resource; never trust client-supplied user_id. Optional PostgreSQL RLS as defense in depth if correctly designed and tested. Separate migration and runtime DB roles; no public DB exposure.
- Input/output: schema validation, parameterized SQL, bounded body sizes, HTML escaping, CSP, HSTS in production, restrictive CORS if needed; no arbitrary URL fetching.
- Data: HTTPS, encrypted disks/backups, minimal fields, encrypted sensitive notes if appropriate with managed keys; no claims of field encryption until implemented. No ad SDKs, third-party trackers, or raw health content in telemetry.
- Secrets: `.env.example` placeholders only; local ignored `.env`; secret manager in production, rotation and least privilege.
- Consent: separate tracking and reminder preferences, versioned policy and revocation. No surprise sharing. Provide transparent email provider disclosure.
- Deletion: revoke sessions, cancel reminders, remove personal records and predictions transactionally or through verified deletion workflow; document backup expiry and provider retention. Export requires active session and recent reauthentication where appropriate.
- Threat model: IDOR, credential stuffing, CSRF, XSS, session theft, leaked logs/backups, duplicate sends, provider data exposure and operator misuse. Record mitigations and residual risks.
- Public release requires jurisdiction-specific privacy/legal assessment (including Nepal and any target markets), clinical review, incident response plan and retention policy. Do not assert HIPAA/GDPR compliance without assessment.

## 14. Testing and acceptance strategy

Unit tests: weighted mean/median/MAD, half-up rounding, leap years, irregular/missing history, zero history, dates in past, phase uncertainty, recommendation eligibility, safety precedence, DST scheduling.
Integration tests: migrations on clean PostgreSQL; period CRUD and overlap concurrency; prediction/job update atomicity; consent cancellation; worker retries, concurrent claims, ambiguous provider result, account deletion/export. Use fake email adapter and synthetic fixtures.
Security tests: unauthorized and cross-account access for every owned endpoint, CSRF, expired/revoked sessions, enumeration resistance, password reset replay, sensitive logging and production config checks.
Frontend: component tests for date and symptom forms; E2E signup/demo login, log/edit period, inspect estimate, log symptoms, see recommendations, set reminder, export/delete. Accessibility checks and mobile widths.
Algorithm evaluation: compare baselines via chronological backtesting, report window width and coverage; clinical validity not established by unit tests.
Operational tests: worker restart, DB outage, email outage, backup restore, health probes, migration upgrade and documented rollback strategy.

Required CI commands (adapt to final tooling): `python -m ruff check .`, `python -m ruff format --check .`, `python -m pytest`, `npm ci`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`, `npx playwright test`. CI must use a disposable test DB and never depend on real email credentials. Require passing checks before merge. Document exact commands in README.

## 15. Deployment and operations

Local Compose: db, api, frontend, worker and optional Mailpit. Production: HTTPS reverse proxy, private PostgreSQL, API and worker processes, static frontend. Run Alembic once per release before starting compatible services; do not run migrations from every worker. Use readiness/liveness probes and non-root containers. Configure UTC clocks, verified email sender/domain (SPF/DKIM/DMARC as applicable), bounded resource limits, privacy-safe error metrics, queue age, failure counts and backup/restore procedures. Alert on worker downtime and failed jobs without health data. Do not deploy publicly until approvals and gates in Section 18. Budget depends on hosting, email volumes and review costs; no current vendor pricing assumed.

## 16. Non-functional acceptance criteria

- Correctness: deterministic algorithms and explicit uncertainty; no fabricated logs or phases.
- Privacy: no unauthorized account access, no private records in caches/logs, export/deletion verified.
- Reliability: restart-safe reminders, bounded retries, no known duplicate delivery under tested normal conditions.
- Accessibility: target WCAG 2.2 AA, keyboard navigation, contrast and screen reader support; test rather than claim certification.
- Performance: initial target p95 under 500 ms for ordinary authenticated CRUD on a documented small test workload, excluding external email; measure before claiming.
- Maintainability: reproducible builds, migrations, typed modules, docs, tests and clear dependency boundaries.

## 17. Master roadmap (8-week planning estimate, not a promise)

All items begin pending. Sequence gates override dates. Solo beginner may need longer; academic demo can omit public deployment, advanced analytics and polish before reducing safety.

### Phase 0 — Requirements and foundation (days 1–4)
- [ ] Record product requirements, MVP boundaries, threat model and algorithm limitations.
- [ ] Initialize repo, Git ignore, Python/Node tooling, lockfiles, Compose DB and test DB.
- [ ] Implement FastAPI app/config/health, SQLAlchemy sessions, Alembic baseline, CI.
- [ ] Write README setup and verification commands; create docs progress tracker.
Gate: clean setup, migration and CI checks pass.

### Phase 1 — Accounts and privacy foundation (days 5–9)
- [ ] User/profile/preferences/consent/session models and migrations.
- [ ] Register, verification, login/logout, reset, secure cookies, CSRF, rate limits.
- [ ] Owner-scoped access patterns, session expiry/revocation, auth tests.
- [ ] Tracking-only and notification consent settings.
Gate: auth lifecycle and cross-account isolation verified.

### Phase 2 — Periods and historical data (days 10–14)
- [ ] Period model, CRUD, open episodes and overlap prevention.
- [ ] Local date validation, spotting handling, history calculation and fixtures.
- [ ] Period history and duration endpoints; transactional tests.
Gate: CRUD, concurrency and date edge cases pass against PostgreSQL.

### Phase 3 — Intelligence (days 15–21)
- [ ] Pure prediction functions and baseline unit tests.
- [ ] Insufficient history, uncertainty, irregularity policy and phase estimation.
- [ ] Prediction snapshots and invalidation logic.
- [ ] Walk-forward evaluator and synthetic report; document limitations.
Gate: deterministic test vectors, baseline comparison, no false certainty.

### Phase 4 — Symptoms, safety, wellness (days 22–28)
- [ ] Catalog, daily log upsert/delete, per-symptom severity and qualifiers.
- [ ] Versioned knowledge schema and source verification workflow.
- [ ] Safety screening and escalation precedence.
- [ ] Recommendation filters, ranking, phase guide, dietary exclusions.
- [ ] Tests for contraindications, urgent symptoms and unknown phase; mark review blockers.
Gate: safety tests pass; clinical review remains required before public release.

### Phase 5 — Reminder automation (days 29–32)
- [ ] Notification migrations, worker, fake provider and email template.
- [ ] 2/3-day choices, timezone conversion, rescheduling/cancellation.
- [ ] Idempotency, leases, bounded retries, unknown outcomes, opt-out.
- [ ] Integration tests for concurrency, outages and consent changes.
Gate: simulated time and delivery tests pass without real emails.

### Phase 6 — Frontend (days 33–43)
- [ ] React/Vite/Tailwind scaffold, design tokens, routing, API client, auth state.
- [ ] Landing/auth/onboarding, dashboard, calendar, period forms.
- [ ] Daily check-in, care, cycle guide, insights.
- [ ] Settings, privacy, error/loading/empty states, responsive accessibility.
- [ ] Connect real APIs; remove placeholder data outside marked demo.
Gate: production build and core E2E flows pass.

### Phase 7 — Hardening (days 44–50)
- [ ] Complete export/deletion and retention implementation.
- [ ] Security threat review, dependency checks, CSRF/IDOR tests, log audit.
- [ ] Algorithm evaluation, safety review, accessibility and performance tests.
- [ ] Operational failure/restart and backup restore tests; address findings.
Gate: all required checks pass; unresolved high-risk findings block deployment.

### Phase 8 — Demo, deployment and documentation (days 51–56)
- [ ] Docker production config, HTTPS/secrets/DB/worker deployment runbook.
- [ ] Synthetic demo dataset, academic report, diagrams, algorithm explanation.
- [ ] User guide, developer guide, medical limitations and privacy policy draft.
- [ ] Verify clean-machine installation and final demo scenario.
- [ ] Only after explicit approval and public release gates, deploy externally.
Gate: reproducible academic demo; public deployment separately approved.

## 18. Definition of done and release gates

Academic prototype done when all mandatory FRs work on synthetic data, tests run successfully, privacy controls are demonstrated, algorithms are explainable, uncertainty is visible, reminders work with fake provider, and installation/demo instructions reproduce the result. No unresolved critical security issue. Document limitations and unfinished optional features.

Public release additionally requires qualified healthcare review of all medical content and escalation logic, appropriate privacy/legal assessment, clinically appropriate prediction validation, production security audit and remediation, verified backup/deletion procedures, email provider privacy review, consent and incident response processes. If any gate is missing, restrict to local/demo mode. This specification is not itself a medical review or compliance certification.

## 19. Academic deliverables and demonstration

Deliver project proposal, SRS, architecture/ER diagrams, algorithm pseudocode and complexity, API documentation, implementation screenshots, test report, baseline evaluation results, limitations, future work and Git history. Prediction complexity O(n) for weighted mean, O(n log n) for median/MAD sorting, bounded n=6; recommendation ranking O(k log k) for k eligible items. Explain why explainable statistics were chosen over deep learning for small personal histories.

Demo sequence: create synthetic account; enter 6–7 historical starts; inspect forecast and calendar; modify history to show variability and updated window; log cramps/fatigue; view filtered care; simulate serious red flag to show escalation; choose reminder and advance fake clock; demonstrate stale job cancellation; export data; verify another account cannot access it; delete demo account.

## 20. Future roadmap (not V1)

Optional Nepali localization, localized food library, installable PWA, opt-in push notifications, printable reports, improved calibrated forecasting after consented evaluation, wearable integration with explicit consent. Do not add fertility claims or automated diagnosis without a separate validated clinical and regulatory project.

## 21. First instruction to execute

Read this entire document. Inspect the repository. Produce a concise implementation plan and create/update the roadmap and decision log. Begin Phase 0 only. Build the foundation, run actual verification, summarize files changed, concepts learned, blockers and exact next milestone. Continue through the phases in order only as authorized by the developer; never bypass verification or safety gates.
