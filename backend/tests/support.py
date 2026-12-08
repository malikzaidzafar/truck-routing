"""Shared test data: recorded fixtures, a fixed clock and Open-Meteo-shaped answers."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from services.weather.openmeteo import VARIABLES, WeatherRequest

FIXTURES = Path(__file__).resolve().parent / "fixtures"
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
CHICAGO = {"label": "Chicago, IL", "lat": 41.8781, "lon": -87.6298}
DENVER = {"label": "Denver, CO", "lat": 39.7392, "lon": -104.9903}
CALM = {
    "wind_speed_10m": 10,
    "wind_gusts_10m": 15,
    "wind_direction_10m": 270,
    "rain": 0,
    "showers": 0,
    "snowfall": 0,
    "temperature_2m": 40,
}
UNITS = {
    "wind_speed_10m": "mp/h",
    "wind_gusts_10m": "mp/h",
    "wind_direction_10m": "°",
    "rain": "inch",
    "showers": "inch",
    "snowfall": "inch",
    "temperature_2m": "°F",
}


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


def _utc(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp).replace(tzinfo=UTC)


def answers(
    request: WeatherRequest,
    weather: Callable[[tuple[float, float]], dict[str, float]] = lambda _: CALM,
    *,
    hourly: Callable[[datetime], dict[str, float]] | None = None,
) -> list[dict[str, Any]]:
    """Open-Meteo-shaped answers for every requested point: ``weather`` by place, constant
    over time, or ``hourly`` by time, the same everywhere."""
    start = datetime.fromisoformat(request.params["start_hour"])
    end = datetime.fromisoformat(request.params["end_hour"])
    hours = int((end - start).total_seconds() // 3600) + 1
    times = [
        datetime.fromtimestamp(start.replace(tzinfo=UTC).timestamp() + 3600 * h, UTC).strftime(
            "%Y-%m-%dT%H:%M"
        )
        for h in range(hours)
    ]
    return [
        {
            "hourly_units": {"time": "iso8601", **UNITS},
            "hourly": {
                "time": times,
                **{
                    v: (
                        [hourly(_utc(t))[v] for t in times]
                        if hourly
                        else [weather(point)[v]] * hours
                    )
                    for v in VARIABLES
                },
            },
        }
        for point in request.points
    ]
