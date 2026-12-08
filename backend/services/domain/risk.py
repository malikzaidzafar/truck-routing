"""Checkpoint risk from the brief's risk table and load rules."""

from dataclasses import dataclass
from enum import StrEnum

from services.domain.rules import (
    LOAD_RULES,
    RAIN_IN_HR,
    SNOW_IN_HR,
    WIND_MPH,
    LoadRule,
    Threshold,
)
from services.domain.types import Conditions, Level


class Condition(StrEnum):
    WIND = "wind"
    RAIN = "rain"
    SNOW = "snow"


@dataclass(frozen=True)
class Cause:
    """A condition that set the checkpoint's level, and the load rule if one raised it."""

    condition: Condition
    value: float
    level: Level
    load_rule: LoadRule | None = None


@dataclass(frozen=True)
class Assessment:
    """``level`` is None when the data can't establish one (Unknown, never Low)."""

    level: Level | None
    causes: tuple[Cause, ...]


def band(value: float, thresholds: tuple[Threshold, ...]) -> Level:
    """The highest level whose threshold ``value`` reaches."""
    level = Level.LOW
    for t in thresholds:
        if value > t.value or (t.inclusive and value == t.value):
            level = t.level
    return level


def wind_cause(wind_mph: float, load_lb: float) -> Cause:
    """Wind level after the load rules, which can only raise it."""
    cause = Cause(Condition.WIND, wind_mph, band(wind_mph, WIND_MPH))
    for rule in LOAD_RULES:
        applies = rule.wind_from_mph <= wind_mph < rule.wind_below_mph
        if applies and load_lb > rule.load_over_lb and rule.level > cause.level:
            cause = Cause(Condition.WIND, wind_mph, rule.level, rule)
    return cause


def assess(conditions: Conditions, load_lb: float) -> Assessment:
    """The worst of load-adjusted wind, rain and snow.

    A known No Travel stands even when other values are missing; otherwise any missing
    value makes the checkpoint Unknown.
    """
    known: list[Cause] = []
    missing = False
    for condition, value in (
        (Condition.WIND, conditions.wind_mph),
        (Condition.RAIN, conditions.rain_in_hr),
        (Condition.SNOW, conditions.snow_in_hr),
    ):
        if value is None:
            missing = True
        elif condition is Condition.WIND:
            known.append(wind_cause(value, load_lb))
        else:
            thresholds = RAIN_IN_HR if condition is Condition.RAIN else SNOW_IN_HR
            known.append(Cause(condition, value, band(value, thresholds)))

    worst = max((c.level for c in known), default=None)
    if worst is None or (missing and worst is not Level.NO_TRAVEL):
        return Assessment(None, ())
    return Assessment(worst, tuple(c for c in known if c.level == worst))
