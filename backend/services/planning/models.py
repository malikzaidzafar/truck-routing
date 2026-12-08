"""What planning keeps between the two calls, and what it returns."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from services.domain.advisories import Advisory
from services.domain.hos import Activity
from services.domain.ranking import Group, Ranking
from services.domain.risk import Cause
from services.domain.types import Conditions, LatLon, Level
from services.planning.trip import Trip
from services.routing.protocol import Route
from services.weather.openmeteo import WeatherRequest


class Notice(StrEnum):
    OVER_GROSS_LIMIT = "over_gross_limit"
    FEWER_ROUTES = "fewer_routes"
    ROUTING_FALLBACK = "routing_fallback"
    # NWS instead of Open-Meteo; its rain and snow are 6-hour averages.
    WEATHER_FALLBACK = "weather_fallback"
    WEATHER_UNAVAILABLE = "weather_unavailable"
    SIMULATED_WEATHER = "simulated_weather"


class WeatherSource(StrEnum):
    BROWSER = "open-meteo"
    SERVER = "open-meteo-server"
    NWS = "nws"
    SIMULATED = "simulated"
    NONE = "none"


@dataclass(frozen=True)
class Site:
    """Where a checkpoint is; when the truck gets there depends on the schedule."""

    mile: float
    point: LatLon
    bearing_deg: float
    timezone: str
    covered_mi: float
    weather_index: int  # into PreparedPlan.weather.points


@dataclass(frozen=True)
class PreparedRoute:
    id: str
    route: Route
    geometry: tuple[LatLon, ...]  # simplified for display
    sites: tuple[Site, ...]


@dataclass(frozen=True)
class PreparedPlan:
    id: str
    trip: Trip
    routes: tuple[PreparedRoute, ...]
    weather: WeatherRequest
    notices: tuple[Notice, ...]
    routing_provider: str
    routing_ms: int


@dataclass(frozen=True)
class MilesByLevel:
    low: float
    moderate: float
    high: float
    severe: float
    no_travel: float
    unknown: float

    @classmethod
    def from_totals(cls, totals: dict[Level | None, float]) -> "MilesByLevel":
        return cls(
            low=totals.get(Level.LOW, 0.0),
            moderate=totals.get(Level.MODERATE, 0.0),
            high=totals.get(Level.HIGH, 0.0),
            severe=totals.get(Level.SEVERE, 0.0),
            no_travel=totals.get(Level.NO_TRAVEL, 0.0),
            unknown=totals.get(None, 0.0),
        )


@dataclass(frozen=True)
class CheckpointResult:
    mile: float
    point: LatLon
    bearing_deg: float
    timezone: str
    covered_mi: float
    eta: datetime
    lead_hours: float
    conditions: Conditions
    level: Level | None
    causes: tuple[Cause, ...]
    advisories: tuple[Advisory, ...]


@dataclass(frozen=True)
class StopResult:
    """A stop the hours-of-service rules call for, where and when it happens."""

    activity: Activity
    start: datetime
    end: datetime
    mile: float
    point: LatLon
    timezone: str
    level: Level | None  # the worst weather where the truck is parked; None if unknown
    advisories: tuple[Advisory, ...]
    earlier_s: float  # rest planning moved this rest earlier ...
    extra_s: float  # ... and made it longer


class ScheduleKind(StrEnum):
    PLANNED = "planned"  # rests planned around the weather; what the ranking uses
    DRIVE_TO_LIMIT = "drive_to_limit"  # drive to each limit, then rest
    CONTINUOUS = "continuous"  # no stops at all, what a plain route planner assumes


@dataclass(frozen=True)
class ScheduleSummary:
    kind: ScheduleKind
    arrival: datetime
    total_seconds: float
    miles_by_level: "MilesByLevel"
    average_risk: float | None
    group: Group


@dataclass(frozen=True)
class RouteResult:
    id: str
    provider: str
    geometry: tuple[LatLon, ...]
    length_mi: float
    total_seconds: float
    arrival: datetime
    miles_by_level: MilesByLevel
    average_risk: float | None
    group: Group
    checkpoints: tuple[CheckpointResult, ...]
    driving_seconds: float
    stops: tuple[StopResult, ...]
    alternatives: tuple[ScheduleSummary, ...]


@dataclass(frozen=True)
class LaterDeparture:
    """When every route is blocked: the first later departure with an unblocked route."""

    departure: datetime
    delay_seconds: float
    route_id: str


@dataclass(frozen=True)
class Plan:
    prepare_id: str
    trip: Trip
    routes: tuple[RouteResult, ...]
    ranking: Ranking
    notices: tuple[Notice, ...]
    routing_provider: str
    weather_source: WeatherSource
    timings_ms: dict[str, int]
    later_departure: LaterDeparture | None = None


@dataclass(frozen=True)
class Prepared:
    """``plan`` is ready at once in paid mode; otherwise the browser fetches ``weather``."""

    prepare_id: str
    routes: tuple[PreparedRoute, ...]
    weather_request: WeatherRequest | None
    plan: Plan | None
