"""Pick the forecast hour that matches the truck's arrival at a checkpoint.

Brief: "using the truck's estimated arrival time at each checkpoint".
"""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from services.domain.types import Conditions

HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class HourlySeries:
    """One location's forecast in US units; value i is stamped ``start + i hours``.

    ``start`` is timezone-aware and on the hour. ``None`` marks a missing value.
    """

    start: datetime
    wind_mph: tuple[float | None, ...]
    gust_mph: tuple[float | None, ...]
    wind_direction_deg: tuple[float | None, ...]
    rain_in: tuple[float | None, ...]
    showers_in: tuple[float | None, ...]
    snow_in: tuple[float | None, ...]
    temperature_f: tuple[float | None, ...]


def _at(values: tuple[float | None, ...], index: int) -> float | None:
    return values[index] if 0 <= index < len(values) else None


def hours_for(series: HourlySeries, eta: datetime) -> tuple[int, int]:
    """The (nearest, ending) series indices for ``eta``; the conditions depend on nothing else.

    - Instantaneous values (wind speed, direction, temperature) use the nearest hour.
    - Hourly totals and maxima (rain, showers, snowfall, gusts) describe the hour *before*
      their stamp, so they use the hour ending at or after the ETA.
    """
    offset = (eta - series.start) / HOUR
    return math.floor(offset + 0.5), math.ceil(offset)


def conditions_at(series: HourlySeries, eta: datetime) -> Conditions:
    """Weather for a truck arriving at ``eta``; hours outside the series are missing."""
    nearest, ending = hours_for(series, eta)

    rain, showers = _at(series.rain_in, ending), _at(series.showers_in, ending)
    return Conditions(
        wind_mph=_at(series.wind_mph, nearest),
        gust_mph=_at(series.gust_mph, ending),
        wind_direction_deg=_at(series.wind_direction_deg, nearest),
        # Brief "Rain" = large-scale rain + convective showers; unknown if either is.
        rain_in_hr=None if rain is None or showers is None else rain + showers,
        snow_in_hr=_at(series.snow_in, ending),
        temperature_f=_at(series.temperature_f, nearest),
    )
