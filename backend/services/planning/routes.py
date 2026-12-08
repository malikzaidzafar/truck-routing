"""Pick a router and get the trip's routes, cached across interval changes."""

import hashlib

from django.conf import settings
from django.core.cache import cache

from services.infra import quotas
from services.infra.errors import NoRoute, RateLimited, UpstreamError, UpstreamTimeout
from services.planning.trip import Trip
from services.routing.alternatives import choose_routes
from services.routing.osrm import OsrmRouter
from services.routing.protocol import Route, Router
from services.routing.tomtom import TomTomRouter

CACHE_SECONDS = 15 * 60
# ponytail: a plan is charged 5 TomTom calls up front (1 request + up to 4 detours) rather
# than counting real calls. Over-counts slightly; never under-counts.
TOMTOM_CALLS_PER_PLAN = 5


def _routers() -> list[Router]:
    routers: list[Router] = []
    key = settings.TOMTOM_API_KEY
    if key and quotas.take("tomtom", TOMTOM_CALLS_PER_PLAN, settings.TOMTOM_DAILY_LIMIT):
        routers.append(TomTomRouter(key))
    routers.append(OsrmRouter())
    return routers


def find_routes(trip: Trip) -> list[Route]:
    """Up to three distinct routes. A router that fails hands over to the next one;
    a router that finds no route ends the search, since the next would agree."""
    # The sampling interval doesn't change the routes, so it isn't part of the key.
    parts = (trip.origin.point, trip.destination.point, trip.departure, trip.gross_weight_lb)
    key = "routes:" + hashlib.sha256(repr(parts).encode()).hexdigest()[:24]
    if (cached := cache.get(key)) is not None:
        return list(cached)
    failure: Exception | None = None
    for router in _routers():
        try:
            routes = choose_routes(
                router,
                trip.origin.point,
                trip.destination.point,
                departure=trip.departure,
                gross_weight_lb=trip.gross_weight_lb,
            )
        except (UpstreamError, UpstreamTimeout, RateLimited) as error:
            failure = error
            continue
        if not routes:
            raise NoRoute("No truck route between these places.")
        cache.set(key, routes, CACHE_SECONDS)
        return routes
    assert failure is not None  # OSRM is always the last router
    raise failure
