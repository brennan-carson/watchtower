from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.monitor import Monitor


class MonitorRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, monitor: Monitor) -> Monitor:
        self.session.add(monitor)
        self.session.commit()
        self.session.refresh(monitor)
        return monitor

    def list_all(self) -> list[Monitor]:
        return list(self.session.scalars(select(Monitor).order_by(Monitor.id)).all())

    def get_by_id(self, monitor_id: int) -> Monitor | None:
        return self.session.get(Monitor, monitor_id)
