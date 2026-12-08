"""Every threshold the app decides with, in one place.

The risk and load tables mirror the brief line by line. The advisory and ranking
constants are this app's own documented choices (ARCHITECTURE.md §5).
"""

from dataclasses import dataclass

from services.domain.types import Level


@dataclass(frozen=True)
class Threshold:
    """The lowest value that reaches ``level``.

    ``inclusive`` is True for "value >= threshold" and False for "value > threshold".
    """

    level: Level
    value: float
    inclusive: bool = True


# Brief, risk table. A value on a shared edge goes to the higher band, except where the
# brief writes a strict ">" for No Travel.

# "Wind: <25 mph | 25–34 | 35–44 | 45–54 | ≥55 mph"
WIND_MPH = (
    Threshold(Level.MODERATE, 25),
    Threshold(Level.HIGH, 35),
    Threshold(Level.SEVERE, 45),
    Threshold(Level.NO_TRAVEL, 55),
)

# "Rain: <0.10 in/hr | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00"
RAIN_IN_HR = (
    Threshold(Level.MODERATE, 0.10),
    Threshold(Level.HIGH, 0.25),
    Threshold(Level.SEVERE, 0.50),
    Threshold(Level.NO_TRAVEL, 1.00, inclusive=False),
)

# "Snow: <0.5 in/hr | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0"
SNOW_IN_HR = (
    Threshold(Level.MODERATE, 0.5),
    Threshold(Level.HIGH, 1.0),
    Threshold(Level.SEVERE, 2.0),
    Threshold(Level.NO_TRAVEL, 3.0, inclusive=False),
)


@dataclass(frozen=True)
class LoadRule:
    """Wind in [wind_from_mph, wind_below_mph) with a load over ``load_over_lb`` is at
    least ``level``."""

    wind_from_mph: float
    wind_below_mph: float
    load_over_lb: float
    level: Level


# Brief, load rules. "≥55 mph → No Travel for any load" is already the wind table's top band.
LOAD_RULES = (
    # "45–54 mph + >30,000 lb → No Travel"
    LoadRule(45, 55, 30_000, Level.NO_TRAVEL),
    # "35–44 mph + >40,000 lb → Severe"
    LoadRule(35, 45, 40_000, Level.SEVERE),
)

# Advisories: informational, never change a level or the ranking.
CROSSWIND_ADVISORY_MPH = 35.0
FREEZING_F = 32.0
LIGHT_TRAILER_MAX_LB = 10_000  # WYDOT: empty trucks overturn at ~38 mph average wind.
LIGHT_TRAILER_WIND_MPH = 35.0
LOW_CONFIDENCE_LEAD_HOURS = 36.0

# Ranking.
INSUFFICIENT_DATA_SHARE = 0.25  # more than this share of miles unassessed
RISK_MILES_DECIMALS = 1  # Severe and High miles are compared at 0.1 mi
AVERAGE_RISK_DECIMALS = 2  # average risk is compared at 0.01
