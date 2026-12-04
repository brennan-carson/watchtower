# Watchtower

Watchtower is an application monitoring and status platform. Register websites and APIs, check their availability and response times on a schedule, detect outages, track incidents, and view historical performance on a dashboard.

It is also a learning project: the goal is a clean, well-documented codebase that demonstrates backend design, API design, database modeling, asynchronous processing, testing, and deployment practices.

## Technology stack

| Area     | Technologies                                                                      |
| -------- | --------------------------------------------------------------------------------- |
| Backend  | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic, HTTPX, pytest, Ruff, mypy |
| Database | PostgreSQL 16                                                                     |
| Frontend | React, TypeScript (strict), Vite, React Router, CSS Modules, Vitest + Testing Library |
| Tooling  | Docker, Docker Compose, GitHub Actions, ESLint, Prettier (Playwright planned)     |

Rationale for each choice: [docs/decisions/0001-technology-stack.md](docs/decisions/0001-technology-stack.md).

## Prerequisites

- Docker Desktop (with Compose v2)
- Python 3.12+ and Node.js 22+ (only needed to run tools outside Docker)
- Git

## Local development setup

```bash
cp .env.example .env     # then edit the password
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/v1/health
- Interactive API docs: http://localhost:8000/docs

Stop with `docker compose down` (add `-v` to also delete the database volume).

### Running without Docker for the app (optional)

Run only the database in Docker and the apps on your machine for faster feedback:

```bash
docker compose up db

# backend (new terminal)
cd backend
python -m venv .venv
.venv/Scripts/activate        # Windows Git Bash; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend
npm install
npm run dev
```

## Running tests and checks

```bash
# backend (from backend/)
pytest
ruff check . && ruff format --check .
mypy app

# frontend (from frontend/)
npm test
npm run lint && npm run format:check
npm run typecheck
```

The same checks run in CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)).

## Documentation

- [Requirements](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Data model](docs/data-model.md)
- [Operations](docs/operations.md)
- [Architecture decision records](docs/decisions/)
- [Repository map](docs/repository-map.md)
- [Agent guidance](AGENTS.md)

## Current development status

**Last reviewed: 2026-12-03.** The foundation includes a backend health endpoint, a frontend page that calls it, PostgreSQL via Compose, automated checks, and a CI workflow. The Compose stack and health page have been verified locally. The first monitor model and Alembic migration are implemented and tested with SQLite; the migration was also applied and checked against local PostgreSQL. MVP decisions are recorded in [ADR 0002](docs/decisions/0002-mvp-data-and-behavior.md).

Monitor creation and listing are available through `POST /api/v1/monitors` and `GET /api/v1/monitors`. Other monitor management, the monitor UI, scheduled checks, and incident handling have not been implemented yet.

**Next intended slice:** connect a small frontend monitor list and creation form to these endpoints, with tests. Build and explain it in manageable stages.
