from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, desc, select
from sqlalchemy.orm import Session

from app.models.check import Check


class CheckRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, check: Check) -> Check:
        self.session.add(check)
        self.session.commit()
        self.session.refresh(check)
        return check

    def get_by_monitor(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
        hours: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> Sequence[Check]:
        """Retrieve checks for a monitor, optionally filtered by time window.

        Args:
            monitor_id: ID of the monitor
            limit: Maximum number of checks to return (default 100)
            offset: Number of checks to skip for pagination
            hours: If set, return only checks from the last N hours
            start_date: If set, return only checks from this date onward
            end_date: If set, return only checks before this date

        Returns:
            Sequence of Check objects, ordered by checked_at DESC (most recent first)
        """
        conditions = [Check.monitor_id == monitor_id]

        # Apply time window filter
        if hours is not None:
            cutoff = datetime.now(UTC) - timedelta(hours=hours)
            conditions.append(Check.checked_at >= cutoff)
        else:
            if start_date is not None:
                conditions.append(Check.checked_at >= start_date)
            if end_date is not None:
                conditions.append(Check.checked_at < end_date)

        query = (
            select(Check)
            .where(and_(*conditions))
            .order_by(desc(Check.checked_at))
            .limit(limit)
            .offset(offset)
        )
        return self.session.scalars(query).all()
