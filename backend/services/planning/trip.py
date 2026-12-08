"""What a driver asks for, checked against the brief and this app's limits."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta

from services.domain import hos_rules
from services.domain.geo import distance_mi
from services.domain.hos import FRESH, DriverState
from services.domain.types import LatLon
from services.infra.errors import ValidationFailed

INTERVALS_MI = (10, 25, 50)  # Brief: "every 10 / 25 / 50 miles"
MAX_CARGO_LB = 50_000
TRUCK_TARE_LB = 35_000
GROSS_LIMIT_LB = 80_000  # federal gross weight limit
DEPARTURE_GRACE = timedelta(minutes=15)
DEPARTURE_HORIZON = timedelta(days=5)
MIN_TRIP_MI = 1.0
MAX_LABEL = 120


@dataclass(frozen=True)
class Endpoint:
    label: str
    lat: float
    lon: float

    @property
    def point(self) -> LatLon:
        return (self.lat, self.lon)


@dataclass(frozen=True)
class Trip:
    origin: Endpoint
    destination: Endpoint
    departure: datetime
    cargo_lb: float
    interval_mi: int
    driver: DriverState = FRESH
    scenario: str | None = None  # a demo scenario: recorded routes, simulated weather

    @property
    def gross_weight_lb(self) -> float:
        return self.cargo_lb + TRUCK_TARE_LB

    @property
    def over_gross_limit(self) -> bool:
        return self.gross_weight_lb > GROSS_LIMIT_LB

    def key(self) -> str:
        """Stable id for identical requests, so repeats reuse cached work."""
        data = asdict(self) | {"departure": self.departure.isoformat()}
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:24]


def _endpoint(name: str, raw: Endpoint) -> Endpoint:
    if not raw.label.strip() or len(raw.label) > MAX_LABEL:
        raise ValidationFailed("Pick a place from the list.", {"field": name})
    if not (-90 <= raw.lat <= 90 and -180 <= raw.lon <= 180):
        raise ValidationFailed("That place has invalid coordinates.", {"field": name})
    return Endpoint(raw.label.strip(), round(raw.lat, 5), round(raw.lon, 5))


def validate_trip(trip: Trip, *, now: datetime) -> Trip:
    """The trip with tidied inputs, or ValidationFailed naming the field at fault."""
    origin = _endpoint("origin", trip.origin)
    destination = _endpoint("destination", trip.destination)
    if distance_mi(origin.point, destination.point) < MIN_TRIP_MI:
        raise ValidationFailed(
            "Origin and destination are the same place.", {"field": "destination"}
        )
    if trip.departure.tzinfo is None:
        raise ValidationFailed("Departure needs a time zone.", {"field": "departure"})
    if not now - DEPARTURE_GRACE <= trip.departure <= now + DEPARTURE_HORIZON:
        raise ValidationFailed(
            "Departure must be between now and 5 days from now.", {"field": "departure"}
        )
    if not 0 <= trip.cargo_lb <= MAX_CARGO_LB:
        raise ValidationFailed("Load must be between 0 and 50,000 lb.", {"field": "cargo_lb"})
    if trip.interval_mi not in INTERVALS_MI:
        raise ValidationFailed("Sample every 10, 25 or 50 miles.", {"field": "interval_mi"})
    return Trip(
        origin,
        destination,
        trip.departure,
        float(trip.cargo_lb),
        trip.interval_mi,
        _driver(trip.driver),
        trip.scenario,
    )


def _driver(driver: DriverState) -> DriverState:
    """Hours the driver has already used: each within its limit and nested in the next."""
    checks = (
        (driver.driven_s, hos_rules.DRIVING_LIMIT_S, "Hours driven today must be 0 to 11."),
        (driver.on_duty_s, hos_rules.WINDOW_LIMIT_S, "Hours on duty today must be 0 to 14."),
        (driver.cycle_s, hos_rules.CYCLE_LIMIT_S, "Cycle hours must be 0 to 70."),
    )
    for value, limit, message in checks:
        if not 0 <= value <= limit:
            raise ValidationFailed(message, {"field": "driver"})
    if not driver.driven_s <= driver.on_duty_s <= driver.cycle_s:
        raise ValidationFailed(
            "Driving is part of on-duty time, and today is part of the cycle.",
            {"field": "driver"},
        )
    return driver
