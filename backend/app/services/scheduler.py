"""Scheduler component that determines which monitors need checks."""

from datetime import UTC, datetime, timedelta

from app.models.check import Check
from app.models.monitor import Monitor


class Scheduler:
    """Determines which monitors are due for checks based on their interval."""

    @staticmethod
    def get_monitors_due_for_check(
        monitors: list[Monitor], checks: dict[int, Check | None]
    ) -> list[Monitor]:
        """Determine which monitors should run a check now.

        A monitor is due if:
        1. It is active, AND
        2. Either no checks exist for it, OR the last check is older than its interval

        Args:
            monitors: List of all monitors
            checks: Dict mapping monitor_id to its most recent Check (or None)

        Returns:
            List of monitors that should run a check now.
        """
        now = datetime.now(UTC)
        due_monitors = []

        for monitor in monitors:
            if not monitor.is_active:
                continue

            last_check = checks.get(monitor.id)
            if last_check is None:
                # No checks yet; this monitor is due
                due_monitors.append(monitor)
            else:
                # Check if enough time has passed since last check
                time_since_last_check = now - last_check.checked_at
                interval = timedelta(seconds=monitor.interval_seconds)
                if time_since_last_check >= interval:
                    due_monitors.append(monitor)

        return due_monitors
