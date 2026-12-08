"""National Weather Service gridpoint forecasts: the fallback when Open-Meteo is unavailable.

US only. Wind and temperature are hourly; rain and snow come as 6-hour totals, spread
evenly over their hours (the UI labels them "6-hour average").
"""

import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

from django.core.cache import cache

from services.domain.hour_selection import HOUR, HourlySeries
from services.domain.types import LatLon
from services.domain.units import to_fahrenheit, to_inches, to_mph
from services.infra.errors import ServiceError
from services.infra.http import request_json

POINTS_URL = "https://api.weather.gov/points/{lat:.4f},{lon:.4f}"
GRID_CACHE_S = 24 * 3600  # a point's forecast grid cell doesn't move
FORECAST_CACHE_S = 3600
WORKERS = 8
# NWS precipitation counts melted snow too. ponytail: subtract snow at a typical 10:1
# snow-to-liquid ratio to estimate rain; real ratios run about 5:1 to 20:1.
SNOW_TO_LIQUID = 10.0

_DURATION = re.compile(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?)?$")
_CONVERT: dict[str, Callable[[float], float]] = {
    "wmoUnit:km_h-1": lambda v: to_mph(v, "km/h"),
    "wmoUnit:mm": lambda v: to_inches(v, "mm"),
    "wmoUnit:degC": lambda v: to_fahrenheit(v, "°C"),
    "wmoUnit:degree_(angle)": float,
}


def _intervals(prop: dict[str, Any]) -> list[tuple[datetime, int, float]]:
    """(start, hours, value in US units) for each forecast interval of a property."""
    convert = _CONVERT[prop["uom"]]
    found = []
    for entry in prop["values"]:
        if entry["value"] is None:
            continue
        start, duration = entry["validTime"].split("/")
        match = _DURATION.match(duration)
        if not match:
            continue
        hours = int(match[1] or 0) * 24 + int(match[2] or 0)
        found.append((datetime.fromisoformat(start), hours, convert(entry["value"])))
    return found


def series_from_grid(properties: dict[str, Any], start: datetime, hours: int) -> HourlySeries:
    """An hourly series stamped like Open-Meteo's: totals and gusts belong to the hour
    *ending* at their stamp, instantaneous values to the hour starting at it."""

    def spread(name: str, *, ending: bool, per_hour: bool) -> list[float | None]:
        values: list[float | None] = [None] * hours
        for begin, length, value in _intervals(properties[name]):
            for k in range(length):
                index = int((begin + (k + ending) * HOUR - start) / HOUR)
                if 0 <= index < hours:
                    values[index] = value / length if per_hour else value
        return values

    rain = spread("quantitativePrecipitation", ending=True, per_hour=True)
    snow = spread("snowfallAmount", ending=True, per_hour=True)
    liquid_rain = [
        None if r is None or s is None else max(r - s / SNOW_TO_LIQUID, 0.0)
        for r, s in zip(rain, snow, strict=True)
    ]
    return HourlySeries(
        start=start,
        wind_mph=tuple(spread("windSpeed", ending=False, per_hour=False)),
        gust_mph=tuple(spread("windGust", ending=True, per_hour=False)),
        wind_direction_deg=tuple(spread("windDirection", ending=False, per_hour=False)),
        rain_in=tuple(liquid_rain),
        showers_in=tuple(0.0 if r is not None else None for r in liquid_rain),
        snow_in=tuple(snow),
        temperature_f=tuple(spread("temperature", ending=False, per_hour=False)),
    )


def _forecast(point: LatLon) -> dict[str, Any]:
    key = f"nws:grid:{point[0]:.4f},{point[1]:.4f}"
    url = cache.get(key)
    if url is None:
        body = request_json("nws", "GET", POINTS_URL.format(lat=point[0], lon=point[1]))
        url = body["properties"]["forecastGridData"]
        cache.set(key, url, GRID_CACHE_S)
    forecast_key = f"nws:forecast:{url}"
    properties: dict[str, Any] | None = cache.get(forecast_key)
    if properties is None:
        properties = request_json("nws", "GET", url)["properties"]
        cache.set(forecast_key, properties, FORECAST_CACHE_S)
    return properties


def fetch_series(points: list[LatLon], start: datetime, hours: int) -> list[HourlySeries | None]:
    """A series per point, in order; None where NWS has nothing (outside the US, errors)."""

    def one(point: LatLon) -> HourlySeries | None:
        try:
            return series_from_grid(_forecast(point), start, hours)
        except (ServiceError, KeyError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(one, points))
