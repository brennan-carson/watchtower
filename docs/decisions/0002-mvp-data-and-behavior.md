# 0002. MVP data model and monitor behavior

- Status: Accepted
- Date: 2026-11-11

## Context

The initial product requirements describe monitoring outcomes but leave the entity model and defaults open. Choosing a narrow, explicit first slice makes the schema testable and avoids building generic configuration before there is a use case. Watchtower is a local-first learning and portfolio project, not yet a multi-user public service.

## Decision

- Start single-user with no `User` table or authentication.
- Use auto-incrementing integer IDs and hard-delete monitors, cascading to their checks and incidents.
- Store timestamps as UTC-aware PostgreSQL `timestamptz`.
- Monitor only with HTTP GET initially. Accept HTTP/HTTPS URLs, follow redirects with a finite limit, and match one exact expected status code (default 200). Do not support request bodies, custom headers, or credentials yet.
- Default interval to 300 seconds; allow 60–86,400 seconds. Default timeout to 10 seconds; allow 1–30 seconds.
- Open an incident after 2 consecutive failures (configurable per monitor from 1–10); resolve on the first successful check.
- Represent open incident state as `resolved_at IS NULL`, not a duplicate status value. Derive current monitor status from active state, latest check, and open incident.
- Keep check results without retention/rollup for the first local MVP. Revisit before a large monitor count or short intervals.
- Permit monitoring local/private targets for local developer convenience. Restrict Watchtower to a trusted local environment; before exposing it to untrusted users, add robust SSRF defenses, including safe redirect handling and destination-address checks.

## Alternatives considered

- **Add users now:** rejected because authentication and multi-tenancy are out of MVP scope and would distract from the monitoring domain. Add ownership before introducing multiple users.
- **UUIDs and soft deletion:** rejected initially; integers and cascade deletion are simpler to understand and sufficient for one local operator. Revisit for public APIs, audit needs, or distributed data creation.
- **Support all HTTP methods and arbitrary request configuration:** rejected for the first slice. GET checks cover ordinary web/API availability and reduce secret handling and validation complexity. Expand after an identified use case.
- **Open on one failure:** rejected as the default because transient failures cause noisy incidents. Two failures are a small, explainable debounce; a per-monitor threshold permits tuning.
- **Require two successes to recover:** rejected; it delays recovery state and adds another rule. Resolve on the first success.
- **Delete/roll up checks immediately:** deferred. Retention adds a cleanup lifecycle and policy before there is data to justify it; unrestricted retention is explicitly not a scaling plan.
- **Block private/local network targets:** deferred for trusted local development because users may want to monitor their own local services. This makes deployment boundaries important; it is not safe to expose this untrusted URL-fetching service as-is.

## Consequences

- The first vertical slice can be built with a small `Monitor` model and validation; `Check` and `Incident` models follow when their features are implemented.
- Defaults are concrete enough for API validation and tests, while still configurable where monitoring behavior varies.
- Integer IDs, cascade deletion, and derived status simplify schema consistency but may need reconsideration for audit/history requirements.
- Monitoring arbitrary destinations is a security-sensitive capability. Local-only access is an explicit MVP constraint, not a production security control.
- Raw checks can accumulate. Add retention and possibly aggregate tables before increasing monitor count or reducing minimum intervals.
