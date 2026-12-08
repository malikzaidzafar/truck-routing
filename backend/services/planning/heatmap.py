"""Corridor heatmap: risk on a grid around the routes, hour by hour for 48 hours.

Same two-step shape as a plan. Public entry points: ``prepare_heatmap`` and
``evaluate_heatmap``.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from django.core.cache import cache

from services.domain.geo import corridor_grid, positions_at
from services.domain.hour_selection import HOUR, HourlySeries, conditions_at
from services.domain.risk import assess
from services.domain.types import LatLon
from services.infra.errors import NotFound
from services.planning.evaluate import PREPARE_ID
from services.planning.models import PreparedPlan
from services.planning.prepare import PREPARED_SECONDS, prepared_key, server_series
from services.weather.openmeteo import (
    LATTICE_DEG,
    WeatherRequest,
    parse_all,
    weather_request,
)

FRAMES = 49  # Brief: "0–48 hour forecast slider"
CORRIDOR_MI = 25
MAX_POINTS = 300
DENSIFY_MI = 2.0
UNKNOWN = -1


@dataclass(frozen=True)
class Heatmap:
    """Hour-major arrays: value for point p at hour h is at index ``h * len(points) + p``.

    Integers keep the payload small; -1 means missing.
    """

    start: datetime
    hours: int
    points: tuple[LatLon, ...]
    levels: tuple[int, ...]
    wind_mph: tuple[int, ...]
    rain_hundredths_in: tuple[int, ...]
    snow_tenths_in: tuple[int, ...]


@dataclass(frozen=True)
class HeatmapPrepared:
    prepare_id: str
    start: datetime
    weather: WeatherRequest


@dataclass(frozen=True)
class HeatmapReady:
    """``heatmap`` is ready at once for a scenario or in paid mode; otherwise the browser
    fetches ``weather``."""

    prepare_id: str
    weather_request: WeatherRequest | None
    heatmap: Heatmap | None


def _key(prepare_id: str) -> str:
    return f"heatmap:{prepare_id}"


def _plan(prepare_id: str) -> PreparedPlan:
    prepared: PreparedPlan | None = (
        cache.get(prepared_key(prepare_id)) if PREPARE_ID.fullmatch(prepare_id) else None
    )
    if prepared is None:
        raise NotFound("This plan has expired. Plan the trip again.")
    return prepared


def _scaled(value: float | None, factor: float) -> int:
    return UNKNOWN if value is None else round(value * factor)


def _frames(
    start: datetime, points: tuple[LatLon, ...], series: list[HourlySeries], load_lb: float
) -> Heatmap:
    levels: list[int] = []
    wind: list[int] = []
    rain: list[int] = []
    snow: list[int] = []
    for hour in range(FRAMES):
        moment = start + hour * HOUR
        for one in series:
            conditions = conditions_at(one, moment)
            level = assess(conditions, load_lb).level
            levels.append(UNKNOWN if level is None else int(level))
            wind.append(_scaled(conditions.wind_mph, 1))
            rain.append(_scaled(conditions.rain_in_hr, 100))
            snow.append(_scaled(conditions.snow_in_hr, 10))
    return Heatmap(start, FRAMES, points, tuple(levels), tuple(wind), tuple(rain), tuple(snow))


def prepare_heatmap(*, prepare_id: str) -> HeatmapReady:
    """Grid points within 25 mi of the plan's routes and the 49 hours to fetch for them."""
    prepared = _plan(prepare_id)
    lines = []
    for prepared_route in prepared.routes:
        route = prepared_route.route
        miles = [k * DENSIFY_MI for k in range(int(route.length_mi / DENSIFY_MI) + 1)]
        lines.append([point for point, _ in positions_at(list(route.points), miles)])
    points = tuple(corridor_grid(lines, CORRIDOR_MI, MAX_POINTS, LATTICE_DEG))
    start = prepared.trip.departure.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    now = datetime.now(UTC)
    weather = weather_request(points, start, start + (FRAMES - 1) * HOUR, now=now)
    cache.set(_key(prepare_id), HeatmapPrepared(prepare_id, start, weather), PREPARED_SECONDS)
    supplied = server_series(prepared.trip, weather)
    if supplied is None:
        return HeatmapReady(prepare_id, weather, None)
    series = [one for one in supplied[0] if one is not None]
    return HeatmapReady(prepare_id, None, _frames(start, points, series, prepared.trip.cargo_lb))


def evaluate_heatmap(*, prepare_id: str, weather: list[Any]) -> Heatmap:
    """Score the browser's forecast for every grid point and hour."""
    prepared = _plan(prepare_id)
    heatmap: HeatmapPrepared | None = cache.get(_key(prepare_id))
    if heatmap is None:
        raise NotFound("This heatmap has expired. Plan the trip again.")
    series = parse_all(weather, heatmap.weather)
    return _frames(heatmap.start, heatmap.weather.points, series, prepared.trip.cargo_lb)
