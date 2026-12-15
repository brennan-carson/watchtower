# Repository map

A guided tour of every file in the repo: what it does and why it exists. For the reasoning behind the design, see [architecture.md](architecture.md).

## 1. System at runtime (Docker Compose)

```mermaid
flowchart LR
    User([You in a browser])

    subgraph Compose[docker compose up]
        FE["frontend container<br/>Vite dev server :5173<br/>serves React app"]
        BE["backend container<br/>uvicorn + FastAPI :8000"]
        DB[("db container<br/>PostgreSQL :5432<br/>volume: pgdata")]
    end

    User -->|1. loads page| FE
    FE -.->|2. JS runs in the browser| User
    User -->|3. fetch health and monitor APIs| BE
    BE -->|"4. monitor/check SQL"| DB
    ENV[".env<br/>(git-ignored)"] -.configures.-> FE
    ENV -.configures.-> BE
    ENV -.configures.-> DB
```

Key point: the React code runs in your browser, not inside the frontend container. The browser calls the backend directly, which is why the backend allows the frontend's origin via CORS.

## 2. Backend request flow

```mermaid
flowchart TD
    Req["HTTP request<br/>/api/v1/*"] --> Main["main.py<br/>creates the app, adds CORS, mounts routes"]
    Main --> Router["api/router.py<br/>adds the /api/v1 prefix, collects endpoint modules"]
    Router --> Endpoint["api/health.py<br/>endpoint function: HTTP in, HTTP out"]
    Endpoint -->|"Depends(get_settings)"| Config["core/config.py<br/>Settings read from env vars"]
    Endpoint --> Schema["schemas/health.py<br/>Pydantic HealthResponse: shape of the health JSON"]
    Router --> MonitorAPI["api/monitors.py<br/>POST/GET /monitors<br/>POST/GET /monitors/{id}/checks"]
    MonitorAPI --> MonitorSchema["schemas/monitor.py<br/>validate requests and responses"]
    MonitorAPI --> Service["services/monitor.py<br/>coordinates monitor operations"]
    Service --> Repo["repositories/monitor.py<br/>SQLAlchemy queries and commit"]
    Repo --> Models["models/monitor.py + check.py<br/>table definitions"]
    Repo -->|Session from get_db| DBmod["core/database.py<br/>engine, Base, session"]
    DBmod --> PG[(PostgreSQL)]
    MonitorAPI --> CheckService["services/check.py<br/>run() for on-demand check<br/>get_history() for retrieval"]
    CheckService -->|HTTPX| Target[Monitored target]
    CheckService --> CheckRepo["repositories/check.py<br/>create() saves check<br/>get_by_monitor() fetches history"]
    CheckRepo --> Models
```

The health endpoint is a liveness check and does not access the database. Monitor create/list and on-demand check endpoints follow the layered path; check execution also makes a bounded outbound HTTP request. Check history retrieval queries the check repository with optional time-window and pagination filters.

## 3. Frontend structure

```mermaid
flowchart TD
    HTML["index.html<br/>page shell with #root"] --> Main["src/main.tsx<br/>mounts React into #root"]
    Main --> App["app/App.tsx<br/>router: URL to page"]
    App --> Layout["components/Layout.tsx<br/>shared header and page frame"]
    Layout --> Feature["features/monitors/MonitorDashboard.tsx<br/>monitor form, list, and check controls"]
    Feature --> CheckHistory["features/monitors/CheckHistory.tsx<br/>display check history with uptime %"]
    CheckHistory --> HistoryServices["services/monitors.ts<br/>fetchCheckHistory()"]
    Feature --> Svc["services/monitors.ts<br/>createMonitor(), fetchMonitors()<br/>runMonitorCheck(), fetchCheckHistory()"]
    Svc --> Api["services/api.ts<br/>GET/POST wrapper and base URL"]
    Feature --> Types["types/monitor.ts<br/>Monitor, Check, CheckHistoryParams types"]
    Feature --> Health["features/health/HealthStatus.tsx<br/>API connectivity status"]
    Api -->|HTTP| Backend[(FastAPI)]
```

## 4. Tooling and delivery

```mermaid
flowchart LR
    Dev[You commit and push] --> GH[GitHub]
    GH --> CI[".github/workflows/ci.yml"]
    CI --> BJ["backend job<br/>ruff check, ruff format --check, mypy, pytest"]
    CI --> FJ["frontend job<br/>eslint, prettier --check, tsc, vitest, build"]
    BJ --> Result{All pass?}
    FJ --> Result
```

## 5. File-by-file guide

### Repository root

| File | Purpose | Why it exists |
| --- | --- | --- |
| `README.md` | Entry point: what the project is, how to run it | First thing anyone (including future you or a recruiter) reads |
| `docker-compose.yml` | Defines the three services and how they connect | One command starts the whole stack, identical on any machine |
| `.env.example` | Template listing every setting | Documents configuration without committing secrets |
| `.env` (you create) | Your real settings | Git-ignored; keeps passwords out of the repo |
| `.gitignore` | Files Git must not track (`.env`, `node_modules`, `.venv`, caches) | Prevents secrets and generated files from being committed |
| `.github/workflows/ci.yml` | Automated checks on every push and PR | Catches broken code before it merges |

### Backend (`backend/`)

| File | Purpose | Why it exists |
| --- | --- | --- |
| `pyproject.toml` | Dependencies and tool settings (Ruff, mypy, pytest) | The modern single source of truth for a Python project |
| `Dockerfile` | Recipe for the backend container image | Reproducible runtime; runs uvicorn with auto-reload |
| `.dockerignore` | Files excluded from the Docker build | Avoids copying `.venv` and caches into the image |
| `alembic.ini` | Alembic settings (logging, migration folder) | Required by Alembic; the DB URL is deliberately not here |
| `migrations/env.py` | Connects Alembic to our settings and `Base.metadata` | Lets Alembic compare models to the database and generate migrations |
| `migrations/script.py.mako` | Template for new migration files | Gives migrations consistent, typed structure |
| `migrations/versions/0001_create_monitors.py` | Creates or removes the monitors table | Version-controlled, repeatable database schema changes |
| `migrations/versions/0002_create_checks.py` | Creates or removes the checks table | Stores each on-demand check result with its monitor relation |
| `app/main.py` | Builds the FastAPI app, adds CORS, includes routes | The entry point uvicorn loads (`app.main:app`) |
| `app/api/router.py` | Aggregates endpoint modules under `/api/v1` | One place for versioning and route registration |
| `app/api/health.py` | The health endpoint | Smallest working example of an endpoint |
| `app/api/monitors.py` | Monitor create/list and on-demand check endpoints | Handles HTTP and delegates monitor operations |
| `app/schemas/health.py` | Pydantic response model | Defines and validates the JSON contract, separate from DB models |
| `app/schemas/monitor.py` | Monitor request and response schemas | Validates input and defines the public response |
| `app/models/monitor.py` | SQLAlchemy `Monitor` table mapping | Defines monitor persistence separately from API schemas |
| `app/models/check.py` | SQLAlchemy `Check` table mapping | Stores outcome, timestamp, elapsed milliseconds, and failure details |
| `app/schemas/check.py` | Pydantic check response schema | Defines the JSON response for a completed check |
| `app/services/monitor.py` | Monitor application operations | Coordinates creation and listing independently of HTTP |
| `app/repositories/monitor.py` | Monitor database operations | Keeps persistence and SQL queries out of the endpoint |
| `app/repositories/check.py` | Check result persistence | Saves each check result independently of HTTP handling |
| `app/services/check.py` | One-off HTTP check execution | Performs bounded GET/redirect handling and persists all outcomes |
| `app/core/config.py` | `Settings` loaded from environment | Keeps configuration out of code |
| `app/core/database.py` | Engine, `Base`, `get_db` session dependency | Checks pooled connections and bounds new PostgreSQL connection attempts to five seconds |
| `app/__init__.py` and sub-package `__init__.py` files | Mark folders as Python packages (empty) | Reliable imports and tooling support |
| `tests/conftest.py` | Sets a dummy `DATABASE_URL` before the app imports | Settings require it; the health test never connects |
| `tests/test_health.py` | Tests the health endpoint | Proves the app starts and responds |
| `tests/test_monitor_migration.py` | Tests migrations, defaults, constraints, and ORM persistence with SQLite | Checks schema behavior without requiring a running database service; PostgreSQL is also verified separately |
| `tests/test_monitors_api.py` | Tests monitor and on-demand check API behavior with SQLite and mocked HTTPX transports | Exercises validation, persistence, network outcomes, and redirects without external requests |

### Frontend (`frontend/`)

| File | Purpose | Why it exists |
| --- | --- | --- |
| `package.json` | Dependencies and npm scripts | Defines how to run, build, lint, and test |
| `package-lock.json` | Exact installed versions | Makes installs identical everywhere (`npm ci`) |
| `index.html` | HTML shell with `#root` | Vite's entry; React renders into it |
| `vite.config.ts` | Dev server and Vitest configuration | Build tool settings; test environment is jsdom |
| `tsconfig.json` | TypeScript compiler options (strict) | Catches type errors at compile time |
| `eslint.config.js` | Lint rules | Finds likely bugs (for example, hooks misuse) |
| `.prettierrc.json`, `.prettierignore` | Formatting rules and exclusions | Consistent style without arguments |
| `Dockerfile`, `.dockerignore` | Frontend container image | Runs the Vite dev server in Compose |
| `src/main.tsx` | Mounts the React app | Application entry point |
| `src/app/App.tsx` | Routes | Maps URLs to pages |
| `src/app/index.css` | Global CSS | Base styles shared by everything |
| `src/components/Layout.tsx` + `.module.css` | Shared page frame | Reusable UI; CSS Module scopes styles to this component |
| `src/features/monitors/MonitorDashboard.tsx` + `.module.css` | Monitor creation form, list, and “Check now” action | Displays monitor configuration and the latest manually requested result |
| `src/features/monitors/MonitorDashboard.test.tsx` | Tests list, create, validation, and manual check results | Protects frontend behavior without making live API requests |
| `src/features/health/*` | Health status component, styles, tests | Feature-based folders keep related code together |
| `src/services/api.ts`, `health.ts`, `monitors.ts` | Typed HTTP calls | Components never call `fetch` directly, so the API layer is replaceable and mockable |
| `src/types/health.ts`, `monitor.ts` | Shared TypeScript types | Mirror health, monitor, and check response shapes |
| `src/test/setup.ts` | Test setup (jest-dom matchers) | Enables assertions like `toBeInTheDocument` |

### Docs (`docs/`)

| File | Purpose |
| --- | --- |
| `requirements.md` | What we are building and what is out of scope |
| `architecture.md` | How the system is structured and why |
| `data-model.md` | Planned entities and unresolved questions |
| `operations.md` | Run, configure, migrate, and test the project |
| `decisions/` | ADRs: a record of each major decision, its alternatives, and trade-offs |
| `repository-map.md` | This file |

## 6. Suggested way to study this

1. **Trace one request end to end.** Start in `frontend/src/features/health/HealthStatus.tsx`, follow it through `services/`, then to `backend/app/main.py`, `api/router.py`, `api/health.py`, and `schemas/health.py`. Open the browser dev tools Network tab to watch it happen.
2. **Break things on purpose.** Stop the backend and watch the UI change. Remove the `.env` value `DATABASE_URL` and read the error. Change the endpoint's returned field and watch the test fail.
3. **Run each tool alone** (`ruff`, `mypy`, `pytest`, `eslint`, `tsc`, `vitest`) and introduce a deliberate error to see what each one catches.
4. **Read the config files last-in-first-out:** `pyproject.toml`, then `docker-compose.yml`, then `ci.yml`. Each is a different view of the same commands.
5. **Explain it back.** Write, in your own words, why settings are not hard-coded, why schemas differ from models, and why the frontend has a `services/` folder. If you cannot, reread the relevant section of [architecture.md](architecture.md).
6. **Add the first small feature yourself** (for example a `GET /api/v1/version` endpoint with its test), using the layers above as a guide.
