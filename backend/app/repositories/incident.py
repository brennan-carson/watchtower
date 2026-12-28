"""Repository layer for incident persistence."""

from collections.abc import Sequence

from sqlalchemy import and_, desc, select
from sqlalchemy.orm import Session

from app.models.incident import Incident


class IncidentRepository:
    """Data access layer for incidents."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, incident: Incident) -> Incident:
        """Create and persist a new incident.

        Args:
            incident: Incident model instance (with monitor_id set)

        Returns:
            The persisted incident with generated ID.
        """
        self.session.add(incident)
        self.session.commit()
        self.session.refresh(incident)
        return incident

    def update(self, incident: Incident) -> Incident:
        """Update an existing incident.

        Args:
            incident: Incident model instance with changes

        Returns:
            The updated incident.
        """
        self.session.merge(incident)
        self.session.commit()
        # Refresh to get updated_at if we add it later
        self.session.refresh(incident)
        return incident

    def get_by_id(self, incident_id: int) -> Incident | None:
        """Retrieve an incident by ID.

        Args:
            incident_id: ID of the incident

        Returns:
            The incident, or None if not found.
        """
        return self.session.scalar(select(Incident).where(Incident.id == incident_id))

    def get_open_incident(self, monitor_id: int) -> Incident | None:
        """Retrieve the open incident for a monitor, if any.

        An incident is open when resolved_at IS NULL.

        Args:
            monitor_id: ID of the monitor

        Returns:
            The open incident, or None if no open incident exists.
        """
        query = select(Incident).where(
            and_(Incident.monitor_id == monitor_id, Incident.resolved_at.is_(None))
        )
        return self.session.scalar(query)

    def get_by_monitor(
        self, monitor_id: int, limit: int = 100, offset: int = 0
    ) -> Sequence[Incident]:
        """Retrieve all incidents for a monitor.

        Args:
            monitor_id: ID of the monitor
            limit: Maximum number of incidents to return
            offset: Number of incidents to skip for pagination

        Returns:
            Sequence of incidents, ordered by started_at DESC (most recent first).
        """
        query = (
            select(Incident)
            .where(Incident.monitor_id == monitor_id)
            .order_by(desc(Incident.started_at))
            .limit(limit)
            .offset(offset)
        )
        return self.session.scalars(query).all()
