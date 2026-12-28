"""Service layer for incident detection and lifecycle management."""

from datetime import UTC, datetime

from app.models.incident import Incident
from app.repositories.check import CheckRepository
from app.repositories.incident import IncidentRepository
from app.repositories.monitor import MonitorRepository


class IncidentService:
    """Manages incident detection, opening, and resolution."""

    def __init__(
        self,
        incident_repository: IncidentRepository,
        check_repository: CheckRepository,
        monitor_repository: MonitorRepository,
    ) -> None:
        self.incident_repository = incident_repository
        self.check_repository = check_repository
        self.monitor_repository = monitor_repository

    def handle_check_result(self, monitor_id: int, success: bool) -> Incident | None:
        """Process a new check result and update incident state.

        Opens an incident if the monitor has N consecutive failures.
        Resolves an open incident if the check succeeds.

        Args:
            monitor_id: ID of the monitor
            success: Whether the check succeeded

        Returns:
            The incident that was opened/resolved, or None if no state change.
        """
        monitor = self.monitor_repository.get_by_id(monitor_id)
        if monitor is None:
            raise LookupError(f"Monitor {monitor_id} does not exist")

        # If check succeeded, try to resolve any open incident
        if success:
            return self._try_resolve_incident(monitor_id)

        # If check failed, check if we should open a new incident
        return self._try_open_incident(monitor_id, monitor.failure_threshold)

    def _try_resolve_incident(self, monitor_id: int) -> Incident | None:
        """Resolve the open incident for a monitor, if one exists.

        Args:
            monitor_id: ID of the monitor

        Returns:
            The resolved incident, or None if no open incident existed.
        """
        open_incident = self.incident_repository.get_open_incident(monitor_id)
        if open_incident is None:
            return None

        open_incident.resolved_at = datetime.now(UTC)
        self.incident_repository.update(open_incident)
        return open_incident

    def _try_open_incident(self, monitor_id: int, failure_threshold: int) -> Incident | None:
        """Open a new incident if the monitor has N consecutive failures.

        Does nothing if an incident is already open.

        Args:
            monitor_id: ID of the monitor
            failure_threshold: Number of consecutive failures needed to open incident

        Returns:
            A newly opened incident, or None if the threshold was not reached or
            an incident is already open.
        """
        # If an incident is already open, don't create another
        if self.incident_repository.get_open_incident(monitor_id) is not None:
            return None

        # Count recent consecutive failures
        consecutive_failures = self._count_consecutive_failures(monitor_id)

        # If we've reached the threshold, open an incident
        if consecutive_failures >= failure_threshold:
            incident = Incident(monitor_id=monitor_id)
            return self.incident_repository.create(incident)

        return None

    def _count_consecutive_failures(self, monitor_id: int) -> int:
        """Count consecutive failures at the end of the check history.

        Args:
            monitor_id: ID of the monitor

        Returns:
            Number of consecutive failed checks (from most recent backward).
            Returns 0 if the most recent check succeeded.
        """
        # Get the most recent checks (limit to monitor's failure threshold + 1 for safety)
        checks = self.check_repository.get_by_monitor(monitor_id, limit=20)

        if not checks:
            return 0

        # Count failures from the most recent backward
        consecutive_failures = 0
        for check in checks:
            if check.success:
                break
            consecutive_failures += 1

        return consecutive_failures
