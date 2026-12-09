from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    monitor_id: int
    checked_at: datetime
    success: bool
    status_code: int | None
    response_time_ms: int | None
    error_message: str | None
