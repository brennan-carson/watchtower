"""Tests for the scheduler component."""

from datetime import UTC, datetime, timedelta

from app.models.check import Check
from app.models.monitor import Monitor
from app.services.scheduler import Scheduler


def test_scheduler_returns_monitors_with_no_checks() -> None:
    """Monitors with no checks are due."""
    monitor = Monitor(
        id=1, name="test", url="https://example.com", is_active=True, interval_seconds=300
    )
    checks: dict[int, Check | None] = {1: None}

    due = Scheduler.get_monitors_due_for_check([monitor], checks)
    assert len(due) == 1
    assert due[0].id == 1


def test_scheduler_returns_monitors_past_interval() -> None:
    """Monitors whose last check is older than their interval are due."""
    monitor = Monitor(
        id=1,
        name="test",
        url="https://example.com",
        is_active=True,
        interval_seconds=300,  # 5 minutes
    )

    # Last check was 10 minutes ago
    old_check = Check(
        id=1,
        monitor_id=1,
        checked_at=datetime.now(UTC) - timedelta(minutes=10),
        success=True,
    )
    checks: dict[int, Check | None] = {1: old_check}

    due = Scheduler.get_monitors_due_for_check([monitor], checks)
    assert len(due) == 1
    assert due[0].id == 1


def test_scheduler_skips_monitors_within_interval() -> None:
    """Monitors whose last check is recent are not due."""
    monitor = Monitor(
        id=1,
        name="test",
        url="https://example.com",
        is_active=True,
        interval_seconds=300,  # 5 minutes
    )

    # Last check was 2 minutes ago
    recent_check = Check(
        id=1,
        monitor_id=1,
        checked_at=datetime.now(UTC) - timedelta(minutes=2),
        success=True,
    )
    checks: dict[int, Check | None] = {1: recent_check}

    due = Scheduler.get_monitors_due_for_check([monitor], checks)
    assert len(due) == 0


def test_scheduler_skips_inactive_monitors() -> None:
    """Inactive monitors are never returned, even if due."""
    monitor = Monitor(
        id=1,
        name="test",
        url="https://example.com",
        is_active=False,  # Inactive
        interval_seconds=300,
    )
    checks: dict[int, Check | None] = {1: None}

    due = Scheduler.get_monitors_due_for_check([monitor], checks)
    assert len(due) == 0


def test_scheduler_returns_multiple_due_monitors() -> None:
    """Returns all monitors that are due, in any order."""
    monitors = [
        Monitor(
            id=1,
            name="monitor1",
            url="https://example1.com",
            is_active=True,
            interval_seconds=300,
        ),
        Monitor(
            id=2,
            name="monitor2",
            url="https://example2.com",
            is_active=True,
            interval_seconds=600,
        ),
        Monitor(
            id=3,
            name="monitor3",
            url="https://example3.com",
            is_active=True,
            interval_seconds=300,
        ),
    ]

    old_check = Check(
        id=1, monitor_id=1, checked_at=datetime.now(UTC) - timedelta(minutes=10), success=True
    )
    recent_check = Check(
        id=2, monitor_id=2, checked_at=datetime.now(UTC) - timedelta(minutes=5), success=True
    )

    checks: dict[int, Check | None] = {
        1: old_check,
        2: recent_check,
        3: None,  # No checks for monitor 3
    }

    due = Scheduler.get_monitors_due_for_check(monitors, checks)

    # Should return monitors 1 (old check) and 3 (no checks)
    # Should NOT return monitor 2 (recent check, within interval)
    assert len(due) == 2
    due_ids = {m.id for m in due}
    assert due_ids == {1, 3}
