"""Open-Meteo forecasts: the request the browser makes, and parsing what comes back.

In free mode the browser calls Open-Meteo itself (the free quota is per IP) and posts
the raw answers to the API, so everything here treats the payload as untrusted. With
OPEN_METEO_API_KEY set the server fetches the same request from the customer endpoint.
"""

import math
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from services.domain.hour_selection import HOUR, HourlySeries
from services.domain.types import LatLon
from services.domain.units import to_fahrenheit, to_inches, to_mph
from services.infra.errors import ForecastOutOfRange, ValidationFailed
from services.infra.http import request_json

FREE_URL = "https://api.open-meteo.com/v1/forecast"
PAID_URL = "https://customer-api.open-meteo.com/v1/forecast"
BATCH_SIZE = 200  # locations per POST
FORECAST_HORIZON = timedelta(days=15)  # Open-Meteo serves today plus 15 days
LATTICE_DEG = 0.05

# Open-Meteo variable → (HourlySeries field, converter, plausible range in US units).
VARIABLES = {
    "wind_speed_10m": ("wind_mph", to_mph, (0, 300)),
    "wind_gusts_10m": ("gust_mph", to_mph, (0, 300)),
    "wind_direction_10m": ("wind_direction_deg", None, (0, 360)),
    "rain": ("rain_in", to_inches, (0, 50)),
    "showers": ("showers_in", to_inches, (0, 50)),
    "snowfall": ("snow_in", to_inches, (0, 50)),
    "temperature_2m": ("temperature_f", to_fahrenheit, (-100, 150)),
}


def snap(point: LatLon) -> LatLon:
    """Nearest point on a 0.05° lattice, so nearby checkpoints share one forecast."""
    return (
        round(round(point[0] / LATTICE_DEG) * LATTICE_DEG, 2),
        round(round(point[1] / LATTICE_DEG) * LATTICE_DEG, 2),
    )


@dataclass(frozen=True)
class WeatherRequest:
    """Everything the browser needs to fetch the forecast: one POST per batch of points."""

    url: str
    params: dict[str, str]
    points: tuple[LatLon, ...]
    batch_size: int = BATCH_SIZE


def _hour(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:00")


def weather_request(
    points: Sequence[LatLon], start: datetime, end: datetime, *, now: datetime
) -> WeatherRequest:
    """Hourly forecast for every point from the hour before ``start`` through ``end``."""
    if end > now + FORECAST_HORIZON:
        raise ForecastOutOfRange("The trip ends beyond the 16-day forecast.")
    params = {
        "hourly": ",".join(VARIABLES),
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "temperature_unit": "fahrenheit",
        "timezone": "GMT",
        # Totals are stamped at the end of their hour, so fetch one hour either side.
        "start_hour": _hour(start - HOUR),
        "end_hour": _hour(end + HOUR),
    }
    return WeatherRequest(FREE_URL, params, tuple(points))


def window(request: WeatherRequest) -> tuple[datetime, int]:
    """The first hour a request covers and how many hours it covers."""
    start = datetime.fromisoformat(request.params["start_hour"]).replace(tzinfo=UTC)
    end = datetime.fromisoformat(request.params["end_hour"]).replace(tzinfo=UTC)
    return start, int((end - start) / HOUR) + 1


def _values(
    raw: Any, length: int, convert: Any, unit: Any, limits: tuple[float, float]
) -> tuple[float | None, ...]:
    if not isinstance(raw, list) or len(raw) != length:
        raise ValidationFailed("Weather series have mismatched lengths.")
    values: list[float | None] = []
    for value in raw:
        if value is None:
            values.append(None)
            continue
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
        ):
            raise ValidationFailed("Weather values must be numbers.")
        converted = convert(value, unit) if convert else float(value)
        if not limits[0] <= converted <= limits[1]:
            raise ValidationFailed("Weather values are out of range.")
        values.append(converted)
    return tuple(values)


def parse_location(raw: Any, request: WeatherRequest) -> HourlySeries:
    """One location's answer, checked against what was asked for and converted to US units."""
    if not isinstance(raw, dict):
        raise ValidationFailed("Each weather entry must be an object.")
    hourly, units = raw.get("hourly"), raw.get("hourly_units")
    if not isinstance(hourly, dict) or not isinstance(units, dict):
        raise ValidationFailed("Weather entries need hourly values and units.")
    times = hourly.get("time")
    expected_start = datetime.fromisoformat(request.params["start_hour"]).replace(tzinfo=UTC)
    expected_end = datetime.fromisoformat(request.params["end_hour"]).replace(tzinfo=UTC)
    expected = int((expected_end - expected_start) / HOUR) + 1
    if not isinstance(times, list) or len(times) != expected:
        raise ValidationFailed("Weather hours don't match the requested range.")
    try:
        if datetime.fromisoformat(times[0]).replace(tzinfo=UTC) != expected_start:
            raise ValidationFailed("Weather hours don't match the requested range.")
        fields = {
            field: _values(hourly.get(name), expected, convert, units.get(name), limits)
            for name, (field, convert, limits) in VARIABLES.items()
        }
    except (TypeError, ValueError) as error:  # includes UnknownUnitError
        raise ValidationFailed("Weather data is malformed.") from error
    return HourlySeries(start=expected_start, **fields)


def parse_all(raw: Any, request: WeatherRequest) -> list[HourlySeries]:
    """The browser's concatenated answers, one per requested point, in request order."""
    if not isinstance(raw, list) or len(raw) != len(request.points):
        raise ValidationFailed("Weather must have one entry per requested point.")
    return [parse_location(entry, request) for entry in raw]


def fetch(request: WeatherRequest, api_key: str) -> list[HourlySeries]:
    """Paid mode: the server makes the browser's request itself, batches in parallel."""

    def batch(points: Sequence[LatLon]) -> list[Any]:
        body = request_json(
            "open-meteo",
            "POST",
            PAID_URL,
            data={
                **request.params,
                "latitude": ",".join(str(p[0]) for p in points),
                "longitude": ",".join(str(p[1]) for p in points),
                "apikey": api_key,
            },
        )
        return body if isinstance(body, list) else [body]

    size = request.batch_size
    batches = [request.points[i : i + size] for i in range(0, len(request.points), size)]
    with ThreadPoolExecutor(max_workers=max(1, len(batches))) as pool:
        answers = [entry for found in pool.map(batch, batches) for entry in found]
    return parse_all(answers, request)
