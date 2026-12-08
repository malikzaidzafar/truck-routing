from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from services.domain.hos import DriverState
from services.infra.errors import ValidationFailed
from services.planning.trip import Endpoint, Trip, validate_trip

H = 3600.0
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
TRIP = Trip(
    Endpoint("Chicago, IL", 41.8781, -87.6298),
    Endpoint("Denver, CO", 39.7392, -104.9903),
    NOW + timedelta(hours=1),
    25_000,
    25,
)


def test_a_valid_trip_is_tidied() -> None:
    trip = validate_trip(
        replace(TRIP, origin=Endpoint(" Chicago, IL ", 41.878123456, -87.6298)), now=NOW
    )
    assert trip.origin == Endpoint("Chicago, IL", 41.87812, -87.6298)


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"origin": Endpoint("", 41.0, -87.0)}, "origin"),
        ({"origin": Endpoint("x" * 121, 41.0, -87.0)}, "origin"),
        ({"destination": Endpoint("Nowhere", 91.0, 0.0)}, "destination"),
        ({"destination": Endpoint("Chicago again", 41.8781, -87.6299)}, "destination"),
        ({"departure": datetime(2026, 12, 8, 13, 0)}, "departure"),
        ({"departure": NOW - timedelta(minutes=16)}, "departure"),
        ({"departure": NOW + timedelta(days=5, minutes=1)}, "departure"),
        ({"cargo_lb": -1}, "cargo_lb"),
        ({"cargo_lb": 50_001}, "cargo_lb"),
        ({"interval_mi": 30}, "interval_mi"),
        ({"driver": DriverState(12 * H, 12 * H, 12 * H)}, "driver"),
        ({"driver": DriverState(0, 15 * H, 15 * H)}, "driver"),
        ({"driver": DriverState(0, 0, 71 * H)}, "driver"),
        ({"driver": DriverState(5 * H, 4 * H, 10 * H)}, "driver"),
        ({"driver": DriverState(5 * H, 10 * H, 8 * H)}, "driver"),
    ],
    ids=[
        "blank_origin",
        "origin_label_too_long",
        "latitude_out_of_range",
        "same_place",
        "departure_without_time_zone",
        "departure_too_far_in_the_past",
        "departure_beyond_5_days",
        "negative_load",
        "load_over_50000",
        "interval_not_in_brief",
        "driven_over_11_hours",
        "on_duty_over_14_hours",
        "cycle_over_70_hours",
        "driven_more_than_on_duty",
        "on_duty_more_than_cycle",
    ],
)
def test_invalid_trips_name_the_field(change: dict[str, object], field: str) -> None:
    with pytest.raises(ValidationFailed) as caught:
        validate_trip(replace(TRIP, **change), now=NOW)  # type: ignore[arg-type]
    assert caught.value.details == {"field": field}


@pytest.mark.parametrize("departure", [NOW - timedelta(minutes=15), NOW + timedelta(days=5)])
def test_departure_window_edges_are_allowed(departure: datetime) -> None:
    assert validate_trip(replace(TRIP, departure=departure), now=NOW).departure == departure


@pytest.mark.parametrize(("cargo", "over"), [(45_000, False), (45_001, True)])
def test_gross_weight_includes_the_tare(cargo: float, over: bool) -> None:
    trip = replace(TRIP, cargo_lb=cargo)
    assert trip.gross_weight_lb == cargo + 35_000
    assert trip.over_gross_limit is over


def test_identical_trips_share_a_key_and_the_interval_changes_it() -> None:
    assert TRIP.key() == replace(TRIP).key()
    assert TRIP.key() != replace(TRIP, interval_mi=10).key()


def test_a_driver_at_every_limit_is_allowed() -> None:
    driver = DriverState(11 * H, 14 * H, 70 * H)
    assert validate_trip(replace(TRIP, driver=driver), now=NOW).driver == driver


def test_driver_hours_change_the_key() -> None:
    assert TRIP.key() != replace(TRIP, driver=DriverState(H, H, H)).key()
