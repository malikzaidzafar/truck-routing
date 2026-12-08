"""Every failure leaves the API as {"error": {"code", "message", "details"}}."""

import logging
from typing import Any

from rest_framework import exceptions
from rest_framework.response import Response

from services.infra.errors import RateLimited, ServiceError

log = logging.getLogger(__name__)

STATUS = {
    "VALIDATION_ERROR": 400,
    "NOT_FOUND": 404,
    "NO_ROUTE": 422,
    "FORECAST_OUT_OF_RANGE": 422,
    "RATE_LIMITED": 429,
    "UPSTREAM_ERROR": 502,
    "UPSTREAM_TIMEOUT": 504,
}


def _envelope(code: str, message: str, details: dict[str, Any], status: int) -> Response:
    return Response({"error": {"code": code, "message": message, "details": details}}, status)


def _retry_after(response: Response, seconds: int) -> Response:
    response["Retry-After"] = str(seconds)
    return response


def handle(exc: Exception, context: dict[str, Any]) -> Response:
    if isinstance(exc, ServiceError):
        response = _envelope(exc.code, exc.message, exc.details, STATUS[exc.code])
        return (
            _retry_after(response, exc.retry_after_s) if isinstance(exc, RateLimited) else response
        )
    if isinstance(exc, exceptions.Throttled):
        wait = int(exc.wait or 60)
        message = f"Too many requests. Try again in {wait} s."
        return _retry_after(_envelope("RATE_LIMITED", message, {"retry_after_s": wait}, 429), wait)
    if isinstance(exc, exceptions.ValidationError):
        details = {"fields": exc.detail}
        return _envelope("VALIDATION_ERROR", "Check the highlighted fields.", details, 400)
    if isinstance(exc, exceptions.APIException):
        return _envelope(str(exc.default_code).upper(), str(exc.detail), {}, exc.status_code)
    log.exception("unhandled error", exc_info=exc)
    return _envelope("INTERNAL_ERROR", "Something went wrong on our side.", {}, 500)
