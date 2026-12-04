from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base, get_db
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    engine = create_engine(f"sqlite:///{(tmp_path / 'monitors.db').as_posix()}")
    Base.metadata.create_all(engine)
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_create_and_list_monitors(client: TestClient) -> None:
    assert client.get("/api/v1/monitors").json() == []

    response = client.post(
        "/api/v1/monitors", json={"name": "  Example  ", "url": "https://example.com"}
    )
    assert response.status_code == 201
    monitor = response.json()
    assert monitor["id"] > 0
    assert monitor["name"] == "Example"
    assert monitor["url"] == "https://example.com/"
    assert monitor["interval_seconds"] == 300
    assert monitor["timeout_seconds"] == 10
    assert monitor["expected_status_code"] == 200
    assert monitor["failure_threshold"] == 2
    assert monitor["is_active"] is True
    assert monitor["created_at"]
    assert monitor["updated_at"]
    assert client.get("/api/v1/monitors").json() == [monitor]


def test_create_with_custom_configuration_and_local_target(client: TestClient) -> None:
    payload = {
        "name": "Local service",
        "url": "http://localhost:8080/health",
        "interval_seconds": 60,
        "timeout_seconds": 30,
        "expected_status_code": 204,
        "failure_threshold": 1,
        "is_active": False,
    }
    response = client.post("/api/v1/monitors", json=payload)
    assert response.status_code == 201
    for key, value in payload.items():
        assert response.json()[key] == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "  "),
        ("name", "x" * 256),
        ("url", "not a URL"),
        ("url", "ftp://example.com"),
        ("url", "https://user:password@example.com"),
        ("interval_seconds", 59),
        ("interval_seconds", 86401),
        ("interval_seconds", "300"),
        ("timeout_seconds", 0),
        ("timeout_seconds", 31),
        ("expected_status_code", 99),
        ("expected_status_code", 600),
        ("failure_threshold", 0),
        ("failure_threshold", 11),
        ("is_active", "true"),
        ("method", "POST"),
    ],
)
def test_invalid_input_is_rejected_without_saving(
    client: TestClient, field: str, value: Any
) -> None:
    payload = {"name": "Example", "url": "https://example.com", field: value}
    assert client.post("/api/v1/monitors", json=payload).status_code == 422
    assert client.get("/api/v1/monitors").json() == []


@pytest.mark.parametrize("missing_field", ["name", "url"])
def test_required_fields(client: TestClient, missing_field: str) -> None:
    payload = {"name": "Example", "url": "https://example.com"}
    del payload[missing_field]
    assert client.post("/api/v1/monitors", json=payload).status_code == 422
