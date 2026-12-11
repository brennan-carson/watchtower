# Data model

Status: MVP baseline recorded in [ADR 0002](decisions/0002-mvp-data-and-behavior.md). `Monitor` and `Check` models and migrations are implemented. `Incident` remains planned. Apply migrations to create tables in a database.

## MVP entities

| Entity | Purpose | Proposed fields |
| --- | --- | --- |
| `Monitor` | Configuration for one target | `id`, `name`, `url`, `interval_seconds`, `timeout_seconds`, `expected_status_code`, `failure_threshold`, `is_active`, `created_at`, `updated_at` |
| `Check` | Outcome of one HTTP attempt | `id`, `monitor_id`, `checked_at`, `success`, `status_code` (nullable), `response_time_ms` (nullable), `error_message` (nullable) |
| `Incident` | A continuous period of detected failure | `id`, `monitor_id`, `started_at`, `resolved_at` (nullable) |

A check can be triggered on demand with `POST /api/v1/monitors/{monitor_id}/checks`. It stores one result; there is no recurring scheduler yet.

## Relationships and behavior

```mermaid
erDiagram
    MONITOR ||--o{ CHECK : "has many"
    MONITOR ||--o{ INCIDENT : "has many"
```

- IDs are auto-incrementing integers for straightforward local development. There is no `User` entity in the single-user MVP.
- All timestamps are timezone-aware and stored in UTC (`timestamptz` in PostgreSQL).
- The model sets `updated_at` on SQLAlchemy-generated updates; direct SQL updates must set it explicitly.
- A `Check` and `Incident` belong to one monitor. Deleting a monitor hard-deletes its checks and incidents via foreign-key cascade; soft deletion is unnecessary before there are users or audit requirements.
- An incident is open exactly when `resolved_at IS NULL`; do not store a second status field that could disagree.
- Allow at most one open incident per monitor. The service enforces this first; consider a PostgreSQL partial unique index as a database-level safeguard when implementing incidents.
- A check does not need a direct incident foreign key initially. The monitor and timestamps are enough to render an incident timeline; add a link only if a concrete query requires it.
- The monitor's current status is derived from its active flag, latest check, and open incident, rather than duplicated in another column.
- Add an index on `Check(monitor_id, checked_at)` for monitor history. Add other indexes in response to real queries.

## Initial behavior defaults

- HTTP `GET` only; no request body, custom headers, or authentication in the first version. Add methods/options when a real use case requires them.
- Accept only `http` and `https` URLs. The local-first version may monitor local/private hosts for developer convenience. Do not expose it to untrusted users or the public internet; before that, implement robust SSRF protections including redirect-target validation.
- Follow redirects, with a bounded redirect count. Measure total elapsed time including redirects.
- Require the exact expected status code; default `200`.
- Default interval: 300 seconds. Allowed interval: 60 to 86,400 seconds. This keeps local load modest while permitting a useful demo.
- Default request timeout: 10 seconds. Allowed timeout: 1 to 30 seconds; enforce it in HTTPX so a slow target cannot tie up a worker indefinitely.
- Open an incident after 2 consecutive failed checks for that monitor. Make the threshold configurable per monitor (1–10); the second consecutive success is not required for recovery—the first success resolves the incident.
- Keep raw check history for the MVP. Add retention and rollups before running many monitors or very short intervals; the 60-second minimum is not a promise of unlimited scale.

## Questions intentionally deferred

- Authentication, multiple users, and ownership boundaries.
- Retention duration, rollup tables, and archival strategy.
- Custom headers, request bodies, credentials, matching response content, and arbitrary status ranges.
- Whether incident-triggering and recovery checks should be explicitly linked to an incident.
- UUID identifiers, soft deletion, and additional indexes. Revisit if deployment or access patterns justify the extra complexity.
