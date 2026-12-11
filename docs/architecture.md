# Architecture

## High-level view

Watchtower is a monolith: one backend codebase and one frontend codebase, deployed together.

```mermaid
flowchart LR
    Browser --> Frontend[React SPA]
    Frontend -->|HTTP/JSON| API[FastAPI backend]
    API --> DB[(PostgreSQL)]
    API -->|manual HTTP GET| Targets[Monitored sites and APIs]
    Scheduler[Scheduler - future] --> Worker[Worker - future]
    Worker --> DB
    Worker -->|HTTPX| Targets[Monitored sites and APIs]
```

## Responsibilities

- **Frontend** (`frontend/`): rendering, routing, client-side state, calling the API. The monitor form/list manages configuration and lets the user trigger one manual check. It contains no business rules such as incident logic.
- **Backend** (`backend/`): validation, business logic, persistence, and on-demand HTTP checks. Recurring checks are not scheduled yet.

Frontend layout: `app/` (root component, routing, global CSS), `components/` (shared UI), `features/` (one folder per feature, with its components, styles, and tests), `services/` (API client code), `types/` (shared TypeScript types).

## Backend layering

```
HTTP request -> API endpoint -> Service -> Repository -> Database
```

| Layer         | Directory           | Responsibility                                                        |
| ------------- | ------------------- | --------------------------------------------------------------------- |
| API           | `app/api/`          | Parse requests, call services, return responses and status codes      |
| Services      | `app/services/`     | Business rules (for example, when an incident opens)                  |
| Repositories  | `app/repositories/` | All SQLAlchemy queries; nothing else touches the session              |
| Models        | `app/models/`       | SQLAlchemy entities that map to tables                                |
| Schemas       | `app/schemas/`      | Pydantic request/response shapes                                      |
| Core          | `app/core/`         | Settings, database engine/session, shared infrastructure              |

Dependencies point downward only: an endpoint never queries the database directly, and a repository never contains business rules.

The monitor create/list feature uses `api`, `core`, `models`, `schemas`, `services`, and `repositories`. The scheduler and workers will be created when needed, so the tree never holds empty placeholders.

## Database interaction

`core/database.py` defines the engine, the declarative `Base`, and a `get_db` dependency that provides one session per request. Endpoints receive a session via FastAPI dependency injection and pass it to services and repositories. Alembic owns schema changes; `migrations/env.py` reads the URL from settings and uses `Base.metadata` for autogeneration.

Models and schemas are kept separate so the database layout can change without breaking the API contract, and so internal columns are never exposed accidentally.

For monitor creation, the API validates the request with `MonitorCreate`, the service constructs a `Monitor`, and the repository saves it and commits the transaction. Listing uses the same service and repository; results are returned in ID order. The service is intentionally thin until additional business rules are needed.

An on-demand check loads its monitor, performs a bounded HTTP GET through HTTPX, and persists the outcome (`Check`) regardless of whether the target returns the expected status or a network failure occurs. Redirects are followed manually with a five-hop limit; only HTTP(S) destinations without embedded credentials are accepted. Response bodies are not downloaded. The Compose-published ports bind to loopback because this MVP deliberately permits trusted local/private targets and is not designed for public exposure.

## Future scheduler and workers

- **Scheduler** (`app/scheduler/`): decides which monitors are due and enqueues work.
- **Worker** (`app/workers/`): performs the HTTPX request, records the check result, and calls the service layer to update incident state.

Both reuse the same services and repositories as the API. The first version will run in the same process (for example an asyncio background task started at app startup) or as a second process using the same image. A database-backed queue is the next step if needed. Redis/Celery are deliberately deferred until measured need.

## Key decisions

- **Monolith**: simplest to build, test, and run locally; boundaries are enforced by layering, so it can be split later.
- **Layered architecture**: each layer is testable alone and changes for one reason.
- **Settings from environment** (`pydantic-settings`): same image runs everywhere; no secrets in code.
- **Synchronous SQLAlchemy for now**: simpler to learn and debug. FastAPI runs sync endpoints in a thread pool. Revisit if the worker needs high concurrency.
- **Liveness health check without a DB call**: keeps the endpoint cheap and independent. A separate readiness check can be added when needed.

Formal records are in [decisions/](decisions/).
