"""Typed failures the API turns into its error envelope (ARCHITECTURE.md §3.4)."""

from typing import Any, ClassVar


class ServiceError(Exception):
    code: ClassVar[str]

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationFailed(ServiceError):
    code = "VALIDATION_ERROR"


class NoRoute(ServiceError):
    code = "NO_ROUTE"


class ForecastOutOfRange(ServiceError):
    code = "FORECAST_OUT_OF_RANGE"


class NotFound(ServiceError):
    """A prepared plan expired or never existed."""

    code = "NOT_FOUND"


class RateLimited(ServiceError):
    code = "RATE_LIMITED"

    def __init__(self, message: str, retry_after_s: int) -> None:
        super().__init__(message, {"retry_after_s": retry_after_s})
        self.retry_after_s = retry_after_s


class UpstreamError(ServiceError):
    code = "UPSTREAM_ERROR"


class UpstreamStatus(UpstreamError):
    """A provider answered with a client error; providers translate the ones they know."""

    def __init__(self, provider: str, status: int, body: Any) -> None:
        super().__init__(f"{provider} answered {status}", {"provider": provider, "status": status})
        self.status = status
        self.body = body


class UpstreamTimeout(ServiceError):
    code = "UPSTREAM_TIMEOUT"
