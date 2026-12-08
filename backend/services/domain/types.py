"""Value types shared across the domain."""

from dataclasses import dataclass
from enum import IntEnum

type LatLon = tuple[float, float]


class Level(IntEnum):
    """Risk levels from the brief, ordered so a larger value is more dangerous.

    Unknown is not a level: missing data is represented as ``None`` and is never Low.
    """

    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True)
class Conditions:
    """Weather at one checkpoint for the hour the truck is there, in US units.

    ``None`` means the value is missing.
    """

    wind_mph: float | None
    gust_mph: float | None
    wind_direction_deg: float | None
    rain_in_hr: float | None
    snow_in_hr: float | None
    temperature_f: float | None
