"""Outbound HTTP: timeouts, retries with jitter, and typed failures.

Query strings are never logged, because some carry API keys.
"""

import logging
import random
import time
from collections.abc import Callable
from functools import cache
from typing import Any

import httpx

from services.infra.errors import RateLimited, UpstreamError, UpstreamStatus, UpstreamTimeout

log = logging.getLogger(__name__)

USER_AGENT = "truck-routing (https://github.com/malikzaidzafar/truck-routing)"
TIMEOUT = httpx.Timeout(20.0, connect=5.0)
RETRIES = 2
BACKOFF_S = 0.5
DEFAULT_RETRY_AFTER_S = 60


@cache
def client() -> httpx.Client:
    """One pooled client per process; httpx clients are thread-safe."""
    return httpx.Client(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})


def _retry_after(response: httpx.Response) -> int:
    try:
        return max(1, int(float(response.headers.get("Retry-After", ""))))
    except ValueError:
        return DEFAULT_RETRY_AFTER_S


def request_json(
    provider: str,
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    http: httpx.Client | None = None,
    sleep: Callable[[float], None] | None = None,
) -> Any:
    """Parsed JSON from a 2xx answer. Timeouts and 5xx are retried with jittered backoff."""
    http = http or client()
    for attempt in range(RETRIES + 1):
        started = time.perf_counter()
        try:
            response = http.request(method, url, params=params, data=data)
        except httpx.TimeoutException:
            failure: Exception = UpstreamTimeout(f"{provider} timed out", {"provider": provider})
        except httpx.TransportError:
            failure = UpstreamError(f"{provider} is unreachable", {"provider": provider})
        else:
            elapsed_ms = round((time.perf_counter() - started) * 1000)
            log.info("upstream %s %s %s %sms", provider, method, response.status_code, elapsed_ms)
            if response.is_success:
                return response.json()
            if response.status_code == 429:
                raise RateLimited(f"{provider} rate limit reached", _retry_after(response))
            if response.status_code < 500:
                raise UpstreamStatus(provider, response.status_code, _body(response))
            failure = UpstreamError(f"{provider} answered {response.status_code}")
        if attempt < RETRIES:
            (sleep or time.sleep)(BACKOFF_S * 2**attempt * random.uniform(0.5, 1.5))
    raise failure


def _body(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text[:500]
