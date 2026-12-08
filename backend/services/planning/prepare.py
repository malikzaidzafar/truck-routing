"""Step one of a plan: routes, checkpoints and the weather the trip needs.

Public entry point for the API: ``prepare_plan``.
"""

from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Any

from django.conf import settings
from django.core.cache import cache

from services.domain import hos_rules
from services.domain.coverage import checkpoint_miles, covered_miles
from services.domain.geo import positions_at, simplify
from services.domain.hos import FRESH, DriverState, HosSchedule
from services.domain.hour_selection import HourlySeries
from services.domain.rest_planner import rest_count
from services.domain.types import LatLon
from services.infra.errors import ValidationFailed
from services.places.search import timezone_at
from services.planning import scenarios
from services.planning.models import (
    Notice,
    Prepared,
    PreparedPlan,
    PreparedRoute,
    Site,
    WeatherSource,
)
from services.planning.routes import find_routes
from services.planning.score import score
from services.planning.trip import Endpoint, Trip, validate_trip
from services.routing.alternatives import WANTED
from services.routing.osrm import OsrmRouter
from services.routing.protocol import Route
from services.weather.openmeteo import (
    FORECAST_HORIZON,
    WeatherRequest,
    fetch,
    snap,
    weather_request,
    window,
)
from services.weather.scenario import scenario_series

PREPARED_SECONDS = 10 * 60
MAX_GEOMETRY_POINTS = 1500
ROUTE_IDS = "ABC"


def prepared_key(prepare_id: str) -> str:
    return f"prepared:{prepare_id}"


def _ms(started: float) -> int:
    return round((perf_counter() - started) * 1000)


def _sites(route: Route, interval_mi: int, lattice: dict[LatLon, int]) -> tuple[Site, ...]:
    miles = checkpoint_miles(route.length_mi, interval_mi)
    sites = []
    for mile, covered, ((lat, lon), bearing) in zip(
        miles, covered_miles(miles), positions_at(list(route.points), miles), strict=True
    ):
        cell = snap((lat, lon))
        index = lattice.setdefault(cell, len(lattice))
        point = (round(lat, 5), round(lon, 5))
        sites.append(Site(mile, point, round(bearing, 1), timezone_at(lat, lon), covered, index))
    return tuple(sites)


def _driver_state(hours: dict[str, float] | None) -> DriverState:
    """The API's hours as the domain's seconds; validation names any out-of-range value."""
    if hours is None:
        return FRESH
    try:
        return DriverState(
            hours["driven_h"] * hos_rules.HOUR_S,
            hours["on_duty_h"] * hos_rules.HOUR_S,
            hours["cycle_h"] * hos_rules.HOUR_S,
        )
    except ValueError:
        raise ValidationFailed("Driver hours are never negative.", {"field": "driver"}) from None


def _weather_end(trip: Trip, routes: list[Route], now: datetime) -> datetime:
    """The last hour any schedule the planner may try can reach.

    The slowest route driven to each limit, plus room for every rest to start 6 h earlier
    and last 6 h longer and for a departure up to 12 h later, cut at the forecast's end.
    The trip itself must still end inside the forecast.
    """
    schedules = [HosSchedule(trip.departure, route.profile, trip.driver) for route in routes]
    arrival = trip.departure + timedelta(seconds=max(s.total_seconds for s in schedules))
    rests = max(rest_count(s) for s in schedules)
    per_rest = hos_rules.REST_EARLIEST_S + max(hos_rules.REST_EXTRA_S)
    slack = timedelta(seconds=hos_rules.DELAY_MAX_S + (rests + 1) * per_rest)
    return max(arrival, min(arrival + slack, now + FORECAST_HORIZON))


def server_series(
    trip: Trip, request: WeatherRequest
) -> tuple[list[HourlySeries | None], WeatherSource] | None:
    """Weather the server can supply itself: a scenario's storms, or Open-Meteo in paid
    mode. None means the browser fetches it."""
    if trip.scenario:
        found = scenarios.scenario(trip.scenario)
        start, hours = window(request)
        storms = scenario_series(
            found.storms, scenarios.anchor(found, trip.departure), request.points, start, hours
        )
        return list(storms), WeatherSource.SIMULATED
    if settings.OPEN_METEO_API_KEY:
        return list(fetch(request, settings.OPEN_METEO_API_KEY)), WeatherSource.SERVER
    return None


def _prepare(trip: Trip, now: datetime) -> PreparedPlan:
    started = perf_counter()
    routes = list(scenarios.scenario_routes(trip.scenario)) if trip.scenario else find_routes(trip)
    routing_ms = _ms(started)

    lattice: dict[LatLon, int] = {}
    prepared_routes = tuple(
        PreparedRoute(
            route_id,
            route,
            tuple(simplify(list(route.points), MAX_GEOMETRY_POINTS)),
            _sites(route, trip.interval_mi, lattice),
        )
        for route_id, route in zip(ROUTE_IDS, routes, strict=False)
    )
    weather = weather_request(
        list(lattice), trip.departure, _weather_end(trip, routes, now), now=now
    )
    provider = routes[0].provider
    notices = tuple(
        notice
        for notice, applies in (
            (Notice.OVER_GROSS_LIMIT, trip.over_gross_limit),
            (Notice.FEWER_ROUTES, len(routes) < WANTED),
            (Notice.ROUTING_FALLBACK, provider == OsrmRouter.name),
            (Notice.SIMULATED_WEATHER, trip.scenario is not None),
        )
        if applies
    )
    return PreparedPlan(trip.key(), trip, prepared_routes, weather, notices, provider, routing_ms)


def prepare_plan(
    *,
    origin: dict[str, Any],
    destination: dict[str, Any],
    departure: datetime,
    cargo_lb: float,
    interval_mi: int,
    driver: dict[str, float] | None = None,
    scenario: str | None = None,
) -> Prepared:
    """Validate the trip and route it. Identical requests within 10 minutes reuse the work.

    A scenario fixes the places; the departure, load and interval are the driver's.
    """
    now = datetime.now(UTC)
    if scenario is not None:
        found = scenarios.scenario(scenario)
        places = (found.origin, found.destination)
    else:
        places = (Endpoint(**origin), Endpoint(**destination))
    trip = validate_trip(
        Trip(*places, departure, cargo_lb, interval_mi, _driver_state(driver), scenario),
        now=now,
    )
    prepared = cache.get(prepared_key(trip.key()))
    if prepared is None:
        prepared = _prepare(trip, now)
        cache.set(prepared_key(prepared.id), prepared, PREPARED_SECONDS)

    started = perf_counter()
    supplied = server_series(prepared.trip, prepared.weather)
    if supplied is None:
        return Prepared(prepared.id, prepared.routes, prepared.weather, None)
    series, source = supplied
    weather_ms = _ms(started)
    started = perf_counter()
    plan = score(prepared, series, source, now=now, timings_ms={})
    plan.timings_ms.update(weather=weather_ms, scoring=_ms(started))
    return Prepared(prepared.id, prepared.routes, None, plan)
