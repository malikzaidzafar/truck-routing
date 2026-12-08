"""Simulated weather for the demo scenarios: no keys, no network, the same answer every time.

A ``Storm`` moves along a track of keyframes timed in hours after the scenario's anchor.
Values are in US units, as Open-Meteo's answers are once converted.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise

from services.domain.geo import distance_mi
from services.domain.hour_selection import HOUR, HourlySeries
from services.domain.types import LatLon

# Between storms: a light westerly, dry, just above freezing.
CALM_WIND_MPH = 8.0
CALM_GUST_MPH = 14.0
CALM_DIRECTION_DEG = 270.0
CALM_TEMPERATURE_F = 34.0


@dataclass(frozen=True)
class Storm:
    """Full strength within ``core_mi`` of its centre, fading to calm at ``edge_mi``, and
    building over ``ramp_h`` at each end of its life. ``track`` is (hour, lat, lon)."""

    track: tuple[tuple[float, float, float], ...]
    core_mi: float
    edge_mi: float
    wind_mph: float = CALM_WIND_MPH
    gust_mph: float = CALM_GUST_MPH
    wind_direction_deg: float = CALM_DIRECTION_DEG
    snow_in: float = 0.0
    rain_in: float = 0.0
    temperature_f: float = CALM_TEMPERATURE_F
    ramp_h: float = 1.0

    def __post_init__(self) -> None:
        if not self.track or any(b[0] <= a[0] for a, b in pairwise(self.track)):
            raise ValueError("a storm's track needs keyframes in time order")
        if not 0 <= self.core_mi < self.edge_mi or self.ramp_h <= 0:
            raise ValueError("a storm needs core < edge and a positive ramp")

    def centre(self, hour: float) -> LatLon:
        """Where the storm is at ``hour``, held at its first and last keyframes."""
        first, last = self.track[0], self.track[-1]
        if hour <= first[0]:
            return first[1], first[2]
        for (h0, lat0, lon0), (h1, lat1, lon1) in pairwise(self.track):
            if hour <= h1:
                t = (hour - h0) / (h1 - h0)
                return lat0 + (lat1 - lat0) * t, lon0 + (lon1 - lon0) * t
        return last[1], last[2]

    def strength(self, point: LatLon, hour: float) -> float:
        """0 (calm) to 1 (full strength) at ``point`` and ``hour``."""
        start, end = self.track[0][0], self.track[-1][0]
        timing = min(1.0, (hour - start) / self.ramp_h, (end - hour) / self.ramp_h)
        if timing <= 0:
            return 0.0
        miles = distance_mi(point, self.centre(hour))
        place = 1.0 - (miles - self.core_mi) / (self.edge_mi - self.core_mi)
        return timing * min(1.0, max(0.0, place))


def _mix(calm: float, peak: float, strength: float) -> float:
    return calm + (peak - calm) * strength


def scenario_series(
    storms: Sequence[Storm],
    anchor: datetime,
    points: Sequence[LatLon],
    start: datetime,
    hours: int,
) -> list[HourlySeries]:
    """An hourly series per point from ``start``. Where storms overlap, each value takes
    the strongest; the wind direction and temperature follow the strongest storm."""
    result = []
    for point in points:
        columns: list[list[float | None]] = [[] for _ in range(7)]
        for h in range(hours):
            hour = (start + h * HOUR - anchor) / HOUR
            values = [CALM_WIND_MPH, CALM_GUST_MPH, CALM_DIRECTION_DEG, 0.0, 0.0, 0.0]
            temperature, strongest = CALM_TEMPERATURE_F, 0.0
            for storm in storms:
                s = storm.strength(point, hour)
                if s <= 0:
                    continue
                values[0] = max(values[0], _mix(CALM_WIND_MPH, storm.wind_mph, s))
                values[1] = max(values[1], _mix(CALM_GUST_MPH, storm.gust_mph, s))
                values[4] = max(values[4], storm.snow_in * s)
                values[3] = max(values[3], storm.rain_in * s)
                if s > strongest:
                    strongest = s
                    values[2] = storm.wind_direction_deg
                    temperature = _mix(CALM_TEMPERATURE_F, storm.temperature_f, s)
            wind, gust, direction, rain, snow, showers = values
            for column, value in zip(
                columns,
                (wind, gust, direction, rain, showers, snow, temperature),
                strict=True,
            ):
                column.append(round(value, 2))
        result.append(HourlySeries(start, *(tuple(column) for column in columns)))
    return result
