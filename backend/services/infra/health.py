"""Liveness check, also used by the frontend to wake a cold server."""

from django.core.cache import cache

_PROBE_KEY = "health:probe"


def check_health() -> dict[str, str]:
    """Report the process as up, and whether the cache answers a round trip."""
    try:
        cache.set(_PROBE_KEY, "1", timeout=5)
        cache_ok = cache.get(_PROBE_KEY) == "1"
    except Exception:  # noqa: BLE001 - any cache backend failure means "unavailable"
        cache_ok = False
    return {"status": "ok", "cache": "ok" if cache_ok else "unavailable"}
