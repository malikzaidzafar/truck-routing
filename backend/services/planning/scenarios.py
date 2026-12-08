"""The demo scenarios: real routes recorded once, simulated storms, no keys and no network.

Storm times are hours after the scenario's anchor: 06:00 at the origin on the departure's
local date. Each scenario departs at its anchor, so its storms always meet the trucks the
same way, whatever day the demo runs; a later departure on the same day meets them later.

Public entry points: ``list_scenarios``, ``scenario``, ``scenario_routes``, ``anchor``.
"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from functools import cache
from pathlib import Path
from zoneinfo import ZoneInfo

from services.domain.schedule import TimeProfile
from services.infra.errors import ValidationFailed
from services.places.search import Place, timezone_at
from services.planning.trip import Endpoint
from services.routing.protocol import Route
from services.weather.scenario import Storm

ROUTES_DIR = Path(__file__).with_name("scenario_routes")
ANCHOR_TIME = time(6, 0)
PROVIDER = "osrm-recorded"


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    description: str
    origin: Endpoint
    destination: Endpoint
    cargo_lb: float
    interval_mi: int
    storms: tuple[Storm, ...]


SALT_LAKE_CITY = Endpoint("Salt Lake City, UT", 40.76078, -111.89105)
OMAHA = Endpoint("Omaha, NE", 41.25654, -95.93450)
CHICAGO = Endpoint("Chicago, IL", 41.87811, -87.62980)
DENVER = Endpoint("Denver, CO", 39.73915, -104.98470)
CLEVELAND = Endpoint("Cleveland, OH", 41.49932, -81.69436)
BUFFALO = Endpoint("Buffalo, NY", 42.88645, -78.87837)
CHEYENNE = Endpoint("Cheyenne, WY", 41.13998, -104.82025)

SCENARIOS = (
    Scenario(
        "wyoming-wind",
        "Wyoming wind",
        "A day of 40 mph south-westerlies on I-80 between Rawlins and Laramie. With 42,000 lb "
        "aboard, the brief's load rule makes that Severe, so the route bends north via Casper.",
        SALT_LAKE_CITY,
        OMAHA,
        42_000,
        25,
        (
            Storm(
                track=((0, 41.55, -106.0), (36, 41.55, -105.8)),
                core_mi=40,
                edge_mi=65,
                wind_mph=40,
                gust_mph=58,
                wind_direction_deg=200,
            ),
        ),
    ),
    Scenario(
        "rest-dodges-storm",
        "Rest stop dodges a storm",
        "Heavy snow sits over western Nebraska overnight. Driving to the limit, the truck "
        "would leave its rest stop straight into it; resting a little longer lets it clear.",
        CHICAGO,
        DENVER,
        30_000,
        25,
        (
            Storm(
                track=((14, 40.3, -101.9), (27, 40.3, -101.7)),
                core_mi=110,
                edge_mi=150,
                wind_mph=30,
                gust_mph=45,
                wind_direction_deg=330,
                snow_in=2.5,
                temperature_f=22,
            ),
        ),
    ),
    Scenario(
        "lake-effect-snow",
        "Lake-effect snow",
        "A band off Lake Erie drops over 2 inches an hour on I-90 around Erie, PA, and "
        "lighter snow falls near Buffalo. The inland route stays clear of the worst.",
        CLEVELAND,
        BUFFALO,
        25_000,
        10,
        (
            Storm(
                track=((0, 42.13, -80.1), (30, 42.13, -80.0)),
                core_mi=15,
                edge_mi=28,
                wind_mph=24,
                gust_mph=38,
                wind_direction_deg=250,
                snow_in=2.4,
                temperature_f=24,
            ),
            Storm(
                track=((0, 42.72, -78.85), (30, 42.72, -78.85)),
                core_mi=10,
                edge_mi=25,
                wind_mph=22,
                gust_mph=35,
                wind_direction_deg=250,
                snow_in=0.8,
                temperature_f=25,
            ),
        ),
    ),
    Scenario(
        "everything-blocked",
        "Everything blocked",
        "A Front Range windstorm with gusts over 70 mph. Every route meets No Travel until "
        "it eases late in the morning.",
        DENVER,
        CHEYENNE,
        20_000,
        10,
        (
            Storm(
                track=((-6, 40.4, -105.0), (5, 40.6, -104.6)),
                core_mi=120,
                edge_mi=180,
                wind_mph=62,
                gust_mph=75,
                wind_direction_deg=290,
            ),
        ),
    ),
)
_BY_ID = {s.id: s for s in SCENARIOS}


def scenario(scenario_id: str) -> Scenario:
    found = _BY_ID.get(scenario_id)
    if found is None:
        raise ValidationFailed("There is no such scenario.", {"field": "scenario"})
    return found


def anchor(found: Scenario, departure: datetime) -> datetime:
    """06:00 at the origin on the departure's local date: hour 0 of the storms."""
    zone = ZoneInfo(timezone_at(*found.origin.point))
    return datetime.combine(departure.astimezone(zone).date(), ANCHOR_TIME, zone)


def next_departure(found: Scenario, now: datetime) -> datetime:
    """Tomorrow's anchor: always inside the allowed departure window."""
    return anchor(found, now + timedelta(days=1))


@dataclass(frozen=True)
class ScenarioCard:
    """A scenario as the trip form needs it: places with time zones and a departure."""

    id: str
    title: str
    description: str
    origin: Place
    destination: Place
    departure: datetime
    cargo_lb: float
    interval_mi: int


def _place(endpoint: Endpoint) -> Place:
    return Place(endpoint.label, endpoint.lat, endpoint.lon, timezone_at(*endpoint.point))


def list_scenarios() -> list[ScenarioCard]:
    """Every scenario with its next departure."""
    now = datetime.now(UTC)
    return [
        ScenarioCard(
            s.id,
            s.title,
            s.description,
            _place(s.origin),
            _place(s.destination),
            next_departure(s, now),
            s.cargo_lb,
            s.interval_mi,
        )
        for s in SCENARIOS
    ]


@cache
def scenario_routes(scenario_id: str) -> tuple[Route, ...]:
    """The routes recorded for a scenario by scripts/record_scenarios.py."""
    raw = json.loads((ROUTES_DIR / f"{scenario_id}.json").read_text())
    return tuple(
        Route(
            points=tuple((lat, lon) for lat, lon in route["points"]),
            profile=TimeProfile(tuple(route["miles"]), tuple(route["seconds"])),
            provider=PROVIDER,
        )
        for route in raw["routes"]
    )
