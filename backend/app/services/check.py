from collections.abc import Sequence
from datetime import datetime
from time import perf_counter_ns

import httpx

from app.models.check import Check
from app.repositories.check import CheckRepository
from app.repositories.incident import IncidentRepository
from app.repositories.monitor import MonitorRepository
from app.services.incident import IncidentService

MAX_REDIRECTS = 5
REDIRECT_STATUS_CODES = {301, 302, 303, 307, 308}


class MonitorNotFoundError(LookupError):
    pass


class InvalidRedirectError(ValueError):
    pass


class TooManyRedirectsError(ValueError):
    pass


class CheckService:
    def __init__(
        self,
        monitor_repository: MonitorRepository,
        check_repository: CheckRepository,
        incident_repository: IncidentRepository | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.monitor_repository = monitor_repository
        self.check_repository = check_repository
        self.incident_repository = incident_repository
        self.transport = transport
        self.incident_service = (
            IncidentService(incident_repository, check_repository, monitor_repository)
            if incident_repository
            else None
        )

    def run(self, monitor_id: int) -> Check:
        monitor = self.monitor_repository.get_by_id(monitor_id)
        if monitor is None:
            raise MonitorNotFoundError(f"Monitor {monitor_id} does not exist")

        started_at = perf_counter_ns()
        status_code: int | None = None
        error_message: str | None = None
        try:
            with httpx.Client(
                timeout=monitor.timeout_seconds,
                transport=self.transport,
                follow_redirects=False,
            ) as client:
                status_code = self._request_status(client, httpx.URL(monitor.url))
        except httpx.TimeoutException:
            error_message = "The request timed out."
        except TooManyRedirectsError:
            error_message = "The target exceeded the redirect limit."
        except InvalidRedirectError:
            error_message = "The target redirected to an unsupported URL."
        except httpx.InvalidURL:
            error_message = "The target redirected to an unsupported URL."
        except httpx.RequestError:
            error_message = "The target could not be reached."

        response_time_ms = (perf_counter_ns() - started_at) // 1_000_000
        success = status_code == monitor.expected_status_code
        if status_code is not None and not success:
            error_message = (
                f"Expected HTTP {monitor.expected_status_code}, received HTTP {status_code}."
            )

        check = self.check_repository.create(
            Check(
                monitor_id=monitor.id,
                success=success,
                status_code=status_code,
                response_time_ms=response_time_ms,
                error_message=error_message,
            )
        )

        # Update incident state based on check result
        if self.incident_service:
            self.incident_service.handle_check_result(monitor_id, success)

        return check

    def get_history(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
        hours: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> Sequence[Check]:
        """Retrieve check history for a monitor.

        Args:
            monitor_id: ID of the monitor
            limit: Maximum number of checks to return (default 100)
            offset: Number of checks to skip for pagination
            hours: If set, return only checks from the last N hours
            start_date: If set, return only checks from this date onward
            end_date: If set, return only checks before this date

        Returns:
            Sequence of Check objects, ordered by checked_at DESC

        Raises:
            MonitorNotFoundError: if monitor does not exist
        """
        monitor = self.monitor_repository.get_by_id(monitor_id)
        if monitor is None:
            raise MonitorNotFoundError(f"Monitor {monitor_id} does not exist")

        return self.check_repository.get_by_monitor(
            monitor_id=monitor_id,
            limit=limit,
            offset=offset,
            hours=hours,
            start_date=start_date,
            end_date=end_date,
        )

    @staticmethod
    def _request_status(client: httpx.Client, url: httpx.URL) -> int:
        for redirect_count in range(MAX_REDIRECTS + 1):
            CheckService._validate_target_url(url)
            with client.stream("GET", url, follow_redirects=False) as response:
                status_code = response.status_code
                location = response.headers.get("location")
                response_url = response.url

            if status_code not in REDIRECT_STATUS_CODES or location is None:
                return status_code
            if redirect_count == MAX_REDIRECTS:
                raise TooManyRedirectsError
            url = response_url.join(location)
        raise TooManyRedirectsError

    @staticmethod
    def _validate_target_url(url: httpx.URL) -> None:
        if url.scheme not in {"http", "https"} or url.username or url.password:
            raise InvalidRedirectError
