from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.check import CheckRepository
from app.repositories.monitor import MonitorRepository
from app.schemas.check import CheckRead
from app.schemas.monitor import MonitorCreate, MonitorRead
from app.services.check import CheckService, MonitorNotFoundError
from app.services.monitor import MonitorService

router = APIRouter(prefix="/monitors", tags=["monitors"])


def get_monitor_service(session: Annotated[Session, Depends(get_db)]) -> MonitorService:
    return MonitorService(MonitorRepository(session))


def get_check_service(session: Annotated[Session, Depends(get_db)]) -> CheckService:
    return CheckService(MonitorRepository(session), CheckRepository(session))


@router.post("", response_model=MonitorRead, status_code=status.HTTP_201_CREATED)
def create_monitor(
    data: MonitorCreate, service: Annotated[MonitorService, Depends(get_monitor_service)]
) -> MonitorRead:
    """Create a monitor configuration; checks are not executed here."""
    return MonitorRead.model_validate(service.create(data))


@router.get("", response_model=list[MonitorRead])
def list_monitors(
    service: Annotated[MonitorService, Depends(get_monitor_service)],
) -> list[MonitorRead]:
    """List monitor configurations in stable ID order."""
    return [MonitorRead.model_validate(monitor) for monitor in service.list_all()]


@router.post("/{monitor_id}/checks", response_model=CheckRead, status_code=status.HTTP_201_CREATED)
def run_check(
    monitor_id: int, service: Annotated[CheckService, Depends(get_check_service)]
) -> CheckRead:
    """Run and persist one bounded HTTP GET check for a monitor."""
    try:
        check = service.run(monitor_id)
    except MonitorNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return CheckRead.model_validate(check)
