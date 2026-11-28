# Spot-On academic project

**Spot-On: An Intelligent Menstrual Cycle Tracking, Prediction and Personalized Wellness Recommendation System**

## Proposal

Build an adult-focused web journal that records periods and daily symptoms, presents explainable calendar estimates, recommends sourced general wellness suggestions, and sends opt-in reminders in a local simulation. The project evaluates reproducibility, data isolation, algorithm behavior, and user-visible uncertainty using synthetic records. It demonstrates full-stack engineering and evaluation without collecting patient data.

## Requirements and design artifacts

The [master specification](../SPOT-ON_MASTER_SPEC.md) is the SRS. Its FR-01 through FR-14 define acceptance criteria and include the application, data model, API, privacy requirements, and threat scope. The [architecture](ARCHITECTURE.md), [API contract](API.md), and [algorithm notes](ALGORITHMS.md) describe implementation choices. The [progress record](PROGRESS.md) contains commands, evidence, and known verification limits.

```mermaid
erDiagram
    USERS ||--|| USER_PROFILES : has
    USERS ||--|| PREFERENCES : sets
    USERS ||--o{ SESSIONS : owns
    USERS ||--o{ AUTH_TOKENS : issues
    USERS ||--o{ CONSENT_RECORDS : grants
    USERS ||--o{ PERIODS : records
    USERS ||--o{ DAILY_LOGS : records
    DAILY_LOGS ||--o{ SYMPTOM_LOGS : contains
    SYMPTOM_CATALOG ||--o{ SYMPTOM_LOGS : defines
    USERS ||--o{ CYCLE_PREDICTIONS : receives
    PERIODS o|--o{ CYCLE_PREDICTIONS : anchors
    CYCLE_PREDICTIONS ||--o{ NOTIFICATION_JOBS : schedules
    USERS ||--o{ FAKE_MAIL : receives
    RECOMMENDATION_CONTENT ||--|| RECOMMENDATION_RULES : constrains
    RECOMMENDATION_CONTENT ||--o{ RECOMMENDATION_FEEDBACK : receives
    USERS ||--o{ RECOMMENDATION_FEEDBACK : leaves
```

The prototype's evaluation compares fixed 28 days, simple mean, median, and the adaptive estimator on held-out synthetic cycles. The results describe small constructed examples and cannot be interpreted as a clinical accuracy claim.

Implementation screenshots from the working synthetic journal are available for the [desktop dashboard](screenshots/dashboard-desktop.png), [mobile dashboard](screenshots/dashboard-mobile.png), and [desktop calendar](screenshots/calendar-desktop.png). To regenerate them, run `node scripts/capture-demo.mjs` from `frontend` with the local stack running.

## Demonstration

1. Open the application and select **Try synthetic demo** for an isolated journal or register with an example.com address and use the fake mailbox to verify it.
2. Open **Calendar** and **Insights** to review the seven synthetic periods and their derived estimate. Edit the most recent start or mark a missing earlier start. Inspect the new window or uncertainty reason.
3. Open **Log**, record cramps and fatigue, then open **Care**. Add a synthetic urgent flag to the same check-in and observe the safety message.
4. Enable reminders in **Settings**. Use the exported scheduled time or the next eligible job time to run the worker with its synthetic clock. Read the quiet email in the fake mailbox. Disable consent or replace the forecast to demonstrate cancellation.
5. Export the journal in **Privacy**. In a second browser context, create a different demo and confirm that a period ID from the first account returns `404`. Confirm deletion from the first account and check that its session loses access.

## Limitations and future work

A calendar cannot confirm ovulation, predict fertility, or establish medical conditions. Care rules and draft knowledge content need qualified clinical review before public release. Fake delivery does not test acceptance or delivery at a real provider. Automated accessibility checks and the small local workload do not establish conformance or hosted capacity. Future work includes Nepali localization, independent study of calibrated uncertainty after appropriate consent, and a provider adapter after review and approval.
