from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.monitor import MonitorRepository
from app.schemas.monitor import MonitorCreate, MonitorRead
from app.services.monitor import MonitorService

router = APIRouter(prefix="/monitors", tags=["monitors"])


def get_monitor_service(session: Annotated[Session, Depends(get_db)]) -> MonitorService:
    return MonitorService(MonitorRepository(session))


@router.post("", response_model=MonitorRead, status_code=status.HTTP_201_CREATED)
def create_monitor(
    data: MonitorCreate, service: Annotated[MonitorService, Depends(get_monitor_service)]
) -> MonitorRead:
    return MonitorRead.model_validate(service.create(data))


@router.get("", response_model=list[MonitorRead])
def list_monitors(
    service: Annotated[MonitorService, Depends(get_monitor_service)],
) -> list[MonitorRead]:
    return [MonitorRead.model_validate(monitor) for monitor in service.list_all()]
