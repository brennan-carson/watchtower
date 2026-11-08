# 0001. Technology stack

- Status: Accepted
- Date: 2026-11-01

## Context

Watchtower is a local-first monitoring platform and a learning/portfolio project. Needs: HTTP APIs, relational storage, periodic background work, a dashboard, strong tooling, and no paid dependencies.

## Decision

| Area            | Choice                                   |
| --------------- | ---------------------------------------- |
| Backend         | Python, FastAPI                          |
| Database        | PostgreSQL, SQLAlchemy ORM, Alembic      |
| Validation      | Pydantic (and pydantic-settings)         |
| HTTP client     | HTTPX                                    |
| Python quality  | pytest, Ruff, mypy                       |
| Frontend        | React, TypeScript, Vite, React Router    |
| Styling         | CSS Modules and plain CSS                |
| Frontend tests  | Vitest, React Testing Library            |
| Delivery        | Docker, Docker Compose, GitHub Actions   |
| E2E (later)     | Playwright                               |

## Alternatives considered

- **FastAPI vs Django/Flask**: Django offers an admin and auth out of the box but hides more of the layering we want to learn. Flask is minimal but lacks built-in validation and OpenAPI. FastAPI gives typed validation, generated docs, and async support.
- **PostgreSQL vs SQLite**: SQLite is simpler, but time-series-style queries, concurrent writers (API plus worker), and production realism favor PostgreSQL.
- **SQLAlchemy vs raw SQL / SQLModel**: SQLAlchemy is the standard, mature, and teaches the real model/session concepts. SQLModel merges models and schemas, which conflicts with our separation goal.
- **Alembic**: the standard companion to SQLAlchemy; alternatives would not integrate as well.
- **HTTPX vs requests/aiohttp**: HTTPX supports sync and async with timeouts and a requests-like API.
- **Ruff vs Black + Flake8 + isort**: one fast tool replaces three.
- **mypy** (added beyond the brief): enforces the type-hint requirement. Pyright is an alternative.
- **Vite vs Next.js/CRA**: the app is a client-rendered dashboard that needs no SSR; Vite is fast and CRA is deprecated.
- **CSS Modules vs Tailwind/CSS-in-JS**: scoped styles with no extra dependency, per requirements.
- **Vitest vs Jest**: shares Vite's config and transforms.
- **Docker Compose vs Kubernetes**: Compose is enough for a single-host monolith.

## Consequences

- Python and TypeScript mean two toolchains and two dependency files, and types are not shared automatically. Frontend types are written by hand for now; generating them from the OpenAPI schema is a possible later step.
- Synchronous SQLAlchemy is chosen initially for simplicity; moving to async later is possible but not free.
- The scheduler and worker design (in-process vs separate process vs queue) is intentionally left for a later ADR.
