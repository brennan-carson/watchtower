# Watchtower agent guidance

Watchtower is a local-first website and API monitoring platform and a learning-focused portfolio project. Favor clear, maintainable solutions that teach practical engineering over large generated implementations.

## Before working

- Read the current development status in [README.md](README.md#current-development-status); verify it against the code and Git rather than assuming it is current.
- Read [requirements](docs/requirements.md), [architecture](docs/architecture.md), [data model](docs/data-model.md), and relevant [ADRs](docs/decisions/README.md) for the task. Use the [repository map](docs/repository-map.md) to understand existing files.
- Preserve existing user changes. Do not commit or push unless asked.

## How to work with the project owner

- Break feature work into manageable stages or vertical slices. Before significant changes, explain what you intend to build.
- Explain important files, responsibilities, architectural decisions, alternatives, and trade-offs; avoid silently making major decisions. Prefer a small working example over generating a complete feature without explanation.
- After a stage, summarize changes, how to verify them, and what the owner should understand before continuing. Report actual test results and any checks not run.

## Architecture and safety

- Keep the monolithic backend and frontend separate. Backend request flow is API endpoint → service → repository → database; keep SQLAlchemy models separate from Pydantic API schemas.
- Follow existing MVP decisions and revisit them explicitly when requirements change. Do not add distributed infrastructure or a monitoring engine merely as scaffolding.
- Keep secrets out of Git and environment-specific settings out of application code. The MVP's arbitrary URL checks are for trusted local use; review SSRF risks, including redirects and private addresses, before any untrusted or public deployment.
- Use Python type hints, strict TypeScript, and the project's existing linting and formatting conventions. Add focused tests for behavior changed.

## Validation and status

- Use the setup and checks in [README.md](README.md#running-tests-and-checks) and [operations](docs/operations.md). Run relevant tests and quality checks; never imply an unrun check passed.
- When a milestone or next intended slice changes, update the README's development status. Update relevant documentation and ADRs when architecture or product decisions change; keep these instructions focused on stable guidance.
