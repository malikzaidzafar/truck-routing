"""Advisories: hazards worth showing that never change a level or the ranking."""

import math
from enum import StrEnum

from services.domain.risk import wind_cause
from services.domain.rules import (
    CROSSWIND_ADVISORY_MPH,
    FREEZING_F,
    LIGHT_TRAILER_MAX_LB,
    LIGHT_TRAILER_WIND_MPH,
    LOW_CONFIDENCE_LEAD_HOURS,
)
from services.domain.types import Conditions, Level


class Advisory(StrEnum):
    GUSTS = "gusts"
    CROSSWIND = "crosswind"
    FREEZING_PRECIPITATION = "freezing_precipitation"
    LIGHT_TRAILER = "light_trailer"
    LOW_CONFIDENCE = "low_confidence"
    PARKED_IN_SEVERE = "parked_in_severe"  # a rest falls on High or worse weather


def crosswind_mph(wind_mph: float, wind_direction_deg: float, road_bearing_deg: float) -> float:
    """The side-on part of the wind. Direction is where the wind comes from; the sine's
    magnitude is the same either way."""
    return wind_mph * abs(math.sin(math.radians(wind_direction_deg - road_bearing_deg)))


def advisories(
    conditions: Conditions, *, road_bearing_deg: float, load_lb: float, lead_hours: float
) -> tuple[Advisory, ...]:
    """Advisories for one checkpoint. Missing values never raise one."""
    found: list[Advisory] = []
    wind, gust = conditions.wind_mph, conditions.gust_mph

    if gust is not None:
        gust_level = wind_cause(gust, load_lb).level
        sustained = wind_cause(wind, load_lb).level if wind is not None else None
        if gust_level >= Level.HIGH and (sustained is None or gust_level > sustained):
            found.append(Advisory.GUSTS)

    direction = conditions.wind_direction_deg
    if (
        wind is not None
        and direction is not None
        and crosswind_mph(wind, direction, road_bearing_deg) >= CROSSWIND_ADVISORY_MPH
    ):
        found.append(Advisory.CROSSWIND)

    temperature, rain = conditions.temperature_f, conditions.rain_in_hr
    if temperature is not None and rain is not None and temperature <= FREEZING_F and rain > 0:
        found.append(Advisory.FREEZING_PRECIPITATION)

    if wind is not None and load_lb < LIGHT_TRAILER_MAX_LB and wind >= LIGHT_TRAILER_WIND_MPH:
        found.append(Advisory.LIGHT_TRAILER)

    if lead_hours > LOW_CONFIDENCE_LEAD_HOURS:
        found.append(Advisory.LOW_CONFIDENCE)

    return tuple(found)
