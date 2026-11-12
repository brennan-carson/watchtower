# Requirements

## Product overview

Watchtower lets a user register websites and APIs ("monitors"), periodically checks them, records availability and response times, detects outages, tracks them as incidents, and shows history on a dashboard. It runs locally with no paid services.

## Core MVP features

1. Register, edit, pause, and delete monitors (name, URL, interval, timeout, expected status, failure threshold; GET only initially).
2. Scheduled HTTP checks recording status, response time, and errors.
3. Outage detection and incident lifecycle (opened, resolved).
4. Dashboard: current status, recent checks, uptime percentage, response-time history.

## Functional requirements

- FR1: A user can create a monitor with a name, HTTP(S) URL, check interval, timeout, expected status code, and consecutive-failure threshold.
- FR1a: The first version supports HTTP GET only, exact status-code matching, and no custom headers, body, or credentials.
- FR2: The system runs each active monitor at its configured interval.
- FR3: Each check stores timestamp, success/failure, status code, response time, and error message.
- FR4: An incident opens after the monitor's configured consecutive-failure threshold and resolves on the first successful check.
- FR5: The API exposes monitors, check results, and incidents for the dashboard.
- FR6: The dashboard shows current status, uptime over a selectable window, and response-time history.

## Nonfunctional requirements

- Runs locally with `docker compose up`; no paid services.
- Secrets and environment-specific settings come from environment variables only.
- Typed code (Python type hints, strict TypeScript) with automated lint, type checks, and tests in CI.
- A slow or failing target must not block other checks.
- Schema changes go through versioned migrations.

## Initial scope boundaries

In scope for MVP: single-user, HTTP/HTTPS GET checks, configurable expected status and failure threshold, in-process scheduler and worker, PostgreSQL storage. Initial defaults and bounds are in [data-model.md](data-model.md).

Out of scope (for now): authentication and multi-tenancy, notifications (email/Slack), TCP/ICMP/DNS checks, distributed workers, message brokers, public status pages, production deployment.

## High-level acceptance criteria

- A monitor registered through the API is checked automatically at its interval.
- A target that fails the configured number of consecutive checks produces one incident; its first successful check resolves it.
- The dashboard displays accurate status and history for each monitor.
- A fresh clone runs end to end following the README, and CI passes.
