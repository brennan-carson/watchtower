from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, field_validator


class MonitorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    url: HttpUrl
    interval_seconds: int = Field(default=300, ge=60, le=86400, strict=True)
    timeout_seconds: int = Field(default=10, ge=1, le=30, strict=True)
    expected_status_code: int = Field(default=200, ge=100, le=599, strict=True)
    failure_threshold: int = Field(default=2, ge=1, le=10, strict=True)
    is_active: bool = Field(default=True, strict=True)

    @field_validator("url")
    @classmethod
    def reject_credentials(cls, url: HttpUrl) -> HttpUrl:
        if url.username is not None or url.password is not None:
            raise ValueError("URLs containing credentials are not supported")
        return url


class MonitorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    interval_seconds: int
    timeout_seconds: int
    expected_status_code: int
    failure_threshold: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
