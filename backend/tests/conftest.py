import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

import httpx
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Must be set before the app is imported; the health test never connects to this database.
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")

from app.api.monitors import get_check_service, get_incident_service
from app.core.database import Base, get_db
from app.main import create_app
from app.repositories.check import CheckRepository
from app.repositories.incident import IncidentRepository
from app.repositories.monitor import MonitorRepository
from app.services.check import CheckService
from app.services.incident import IncidentService


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    engine = create_engine(f"sqlite:///{(tmp_path / 'monitors.db').as_posix()}")
    Base.metadata.create_all(engine)
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    def handle_request(request: httpx.Request) -> httpx.Response:
        if request.url.host == "redirect.test":
            return httpx.Response(302, headers={"Location": "https://ok.test/final"})
        if request.url.host == "unsafe-redirect.test":
            return httpx.Response(302, headers={"Location": "file:///private/target"})
        if request.url.host == "credential-redirect.test":
            return httpx.Response(
                302, headers={"Location": "https://user:password@ok.test/private"}
            )
        if request.url.host == "too-many.test":
            return httpx.Response(302, headers={"Location": "https://too-many.test/again"})
        if request.url.host == "timeout.test":
            raise httpx.ReadTimeout("simulated timeout", request=request)
        if request.url.host == "connection-error.test":
            raise httpx.ConnectError("simulated connection failure", request=request)
        if request.url.host == "unavailable.test":
            return httpx.Response(503)
        return httpx.Response(200)

    def override_get_check_service(
        session: Annotated[Session, Depends(get_db)],
    ) -> CheckService:
        transport = httpx.MockTransport(handle_request)
        return CheckService(
            MonitorRepository(session),
            CheckRepository(session),
            IncidentRepository(session),
            transport,
        )

    def override_get_incident_service(
        session: Annotated[Session, Depends(get_db)],
    ) -> IncidentService:
        return IncidentService(
            IncidentRepository(session), CheckRepository(session), MonitorRepository(session)
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_check_service] = override_get_check_service
    app.dependency_overrides[get_incident_service] = override_get_incident_service
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
