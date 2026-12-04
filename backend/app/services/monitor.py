from app.models.monitor import Monitor
from app.repositories.monitor import MonitorRepository
from app.schemas.monitor import MonitorCreate


class MonitorService:
    def __init__(self, repository: MonitorRepository) -> None:
        self.repository = repository

    def create(self, data: MonitorCreate) -> Monitor:
        monitor = Monitor(
            name=data.name,
            url=str(data.url),
            interval_seconds=data.interval_seconds,
            timeout_seconds=data.timeout_seconds,
            expected_status_code=data.expected_status_code,
            failure_threshold=data.failure_threshold,
            is_active=data.is_active,
        )
        return self.repository.create(monitor)

    def list_all(self) -> list[Monitor]:
        return self.repository.list_all()
