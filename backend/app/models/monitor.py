from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.check import Check
    from app.models.incident import Incident


class Monitor(Base):
    __tablename__ = "monitors"
    __table_args__ = (
        CheckConstraint("interval_seconds BETWEEN 60 AND 86400", name="ck_monitor_interval"),
        CheckConstraint("timeout_seconds BETWEEN 1 AND 30", name="ck_monitor_timeout"),
        CheckConstraint("expected_status_code BETWEEN 100 AND 599", name="ck_monitor_status_code"),
        CheckConstraint("failure_threshold BETWEEN 1 AND 10", name="ck_monitor_failure_threshold"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    url: Mapped[str] = mapped_column(Text)
    interval_seconds: Mapped[int] = mapped_column(Integer, server_default=text("300"))
    timeout_seconds: Mapped[int] = mapped_column(Integer, server_default=text("10"))
    expected_status_code: Mapped[int] = mapped_column(Integer, server_default=text("200"))
    failure_threshold: Mapped[int] = mapped_column(Integer, server_default=text("2"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    checks: Mapped[list["Check"]] = relationship(
        back_populates="monitor", cascade="all, delete-orphan", passive_deletes=True
    )
    incidents: Mapped[list["Incident"]] = relationship(
        back_populates="monitor", cascade="all, delete-orphan", passive_deletes=True
    )
