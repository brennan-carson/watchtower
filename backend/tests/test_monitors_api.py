from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any

import httpx
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.monitors import get_check_service
from app.core.database import Base, get_db
from app.main import create_app
from app.repositories.check import CheckRepository
from app.repositories.monitor import MonitorRepository
from app.services.check import CheckService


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
        return CheckService(MonitorRepository(session), CheckRepository(session), transport)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_check_service] = override_get_check_service
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def create_monitor(client: TestClient, url: str, expected_status_code: int = 200) -> int:
    response = client.post(
        "/api/v1/monitors",
        json={"name": "Example", "url": url, "expected_status_code": expected_status_code},
    )
    assert response.status_code == 201
    return int(response.json()["id"])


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


def test_run_check_records_expected_response(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    first = client.post(f"/api/v1/monitors/{monitor_id}/checks")
    second = client.post(f"/api/v1/monitors/{monitor_id}/checks")

    assert first.status_code == 201
    result = first.json()
    assert result["monitor_id"] == monitor_id
    assert result["success"] is True
    assert result["status_code"] == 200
    assert result["response_time_ms"] >= 0
    assert result["error_message"] is None
    assert result["checked_at"]
    assert second.json()["id"] != result["id"]


def test_run_check_marks_unexpected_status_as_failure(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://unavailable.test", expected_status_code=200)

    response = client.post(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 201
    assert response.json()["success"] is False
    assert response.json()["status_code"] == 503
    assert response.json()["error_message"] == "Expected HTTP 200, received HTTP 503."


@pytest.mark.parametrize(
    ("host", "expected_error"),
    [
        ("timeout.test", "The request timed out."),
        ("connection-error.test", "The target could not be reached."),
        ("unsafe-redirect.test", "The target redirected to an unsupported URL."),
        ("credential-redirect.test", "The target redirected to an unsupported URL."),
        ("too-many.test", "The target exceeded the redirect limit."),
    ],
)
def test_run_check_persists_network_failures(
    client: TestClient, host: str, expected_error: str
) -> None:
    monitor_id = create_monitor(client, f"https://{host}/")

    response = client.post(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 201
    assert response.json()["success"] is False
    assert response.json()["status_code"] is None
    assert response.json()["response_time_ms"] >= 0
    assert response.json()["error_message"] == expected_error


def test_run_check_follows_bounded_http_redirects(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://redirect.test/start")

    response = client.post(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["status_code"] == 200


def test_run_check_returns_404_for_missing_monitor(client: TestClient) -> None:
    response = client.post("/api/v1/monitors/999/checks")

    assert response.status_code == 404


def test_get_check_history_returns_empty_list_for_new_monitor(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 200
    assert response.json() == []


def test_get_check_history_returns_checks_in_descending_order(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    client.post(f"/api/v1/monitors/{monitor_id}/checks")
    client.post(f"/api/v1/monitors/{monitor_id}/checks")
    client.post(f"/api/v1/monitors/{monitor_id}/checks")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 200
    checks = response.json()
    assert len(checks) == 3
    for i in range(len(checks) - 1):
        assert checks[i]["checked_at"] >= checks[i + 1]["checked_at"]


def test_get_check_history_respects_limit_and_offset(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    for _ in range(5):
        client.post(f"/api/v1/monitors/{monitor_id}/checks")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks?limit=2&offset=0")
    checks_page1 = response.json()
    assert len(checks_page1) == 2

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks?limit=2&offset=2")
    checks_page2 = response.json()
    assert len(checks_page2) == 2

    assert checks_page1[0]["id"] != checks_page2[0]["id"]


def test_get_check_history_returns_404_for_missing_monitor(client: TestClient) -> None:
    response = client.get("/api/v1/monitors/999/checks")

    assert response.status_code == 404


def test_get_check_history_respects_hours_filter(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    client.post(f"/api/v1/monitors/{monitor_id}/checks")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks?hours=1")
    assert len(response.json()) == 1

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks?hours=0")
    assert response.status_code == 422


def test_get_check_history_default_limit_is_100(client: TestClient) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    for _ in range(5):
        client.post(f"/api/v1/monitors/{monitor_id}/checks")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks")

    assert response.status_code == 200
    assert len(response.json()) == 5


@pytest.mark.parametrize(
    ("params", "expected_status"),
    [
        ("limit=0", 422),
        ("limit=1001", 422),
        ("offset=-1", 422),
        ("hours=0", 422),
        ("hours=8761", 422),
    ],
)
def test_get_check_history_validates_query_parameters(
    client: TestClient, params: str, expected_status: int
) -> None:
    monitor_id = create_monitor(client, "https://ok.test/health")

    response = client.get(f"/api/v1/monitors/{monitor_id}/checks?{params}")

    assert response.status_code == expected_status
