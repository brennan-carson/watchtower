# Data model

Status: draft. No tables exist yet; this describes the entities anticipated for the MVP.

## Anticipated entities

| Entity     | Purpose                         | Key fields (tentative)                                                                |
| ---------- | ------------------------------- | ------------------------------------------------------------------------------------- |
| `Monitor`  | A website or API to watch       | id, name, url, method, interval_seconds, timeout_seconds, expected_status, is_active, created_at |
| `Check`    | One execution of a monitor      | id, monitor_id, checked_at, success, status_code, response_time_ms, error_message     |
| `Incident` | A period of sustained failure   | id, monitor_id, started_at, resolved_at (nullable), status                            |

## Relationships

```mermaid
erDiagram
    MONITOR ||--o{ CHECK : "has many"
    MONITOR ||--o{ INCIDENT : "has many"
```

- A monitor has many checks and many incidents; each check and incident belongs to exactly one monitor.
- Incident-to-check linkage (which checks triggered or resolved it) is undecided.

## Open questions

1. Single-user or multi-user? This determines whether a `User` table and `owner_id` are needed now.
2. How long is check history kept? Raw checks grow fast (a 1-minute interval is about 525,000 rows per monitor per year). Options: retention deletion or rollups.
3. Is incident status derived (`resolved_at IS NULL`) or stored?
4. How many consecutive failures open an incident, and is it global or per monitor?
5. Which request options does a monitor need: headers, body, auth, redirects, TLS verification?
6. How is "expected" defined: single status code, a range, or body content match?
7. Are timestamps always stored in UTC (`timestamptz`)? Recommended: yes.
8. Primary key type: integer vs UUID?
9. Should deleting a monitor cascade to its checks and incidents, or soft-delete?
10. Which indexes support the dashboard queries (likely `(monitor_id, checked_at)`)?
