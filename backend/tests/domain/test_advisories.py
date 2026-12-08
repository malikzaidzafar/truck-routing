import pytest

from services.domain.advisories import Advisory, advisories, crosswind_mph
from services.domain.types import Conditions

NORTHBOUND = 0.0


def check(
    *, load_lb: float = 20_000, lead_hours: float = 6, **overrides: float | None
) -> tuple[Advisory, ...]:
    values: dict[str, float | None] = {
        "wind_mph": 10.0,
        "gust_mph": 15.0,
        "wind_direction_deg": 0.0,  # head-on for a northbound truck
        "rain_in_hr": 0.0,
        "snow_in_hr": 0.0,
        "temperature_f": 50.0,
    }
    return advisories(
        Conditions(**(values | overrides)),
        road_bearing_deg=NORTHBOUND,
        load_lb=load_lb,
        lead_hours=lead_hours,
    )


def test_calm_weather_has_no_advisories() -> None:
    assert check() == ()


@pytest.mark.parametrize(
    ("direction", "expected"), [(90, 40), (270, 40), (0, 0), (180, 0), (30, 20)]
)
def test_crosswind_is_the_side_on_component(direction: float, expected: float) -> None:
    assert crosswind_mph(40, direction, NORTHBOUND) == pytest.approx(expected, abs=1e-9)


def test_crosswind_advisory_at_35_mph_side_on() -> None:
    assert Advisory.CROSSWIND in check(wind_mph=35, wind_direction_deg=90)


def test_head_wind_is_not_a_crosswind() -> None:
    assert Advisory.CROSSWIND not in check(wind_mph=50, wind_direction_deg=0)


def test_gusts_flagged_when_they_reach_high_above_the_sustained_level() -> None:
    assert Advisory.GUSTS in check(wind_mph=20, gust_mph=38)


def test_gusts_not_flagged_below_high() -> None:
    assert Advisory.GUSTS not in check(wind_mph=10, gust_mph=30)


def test_gusts_not_flagged_when_sustained_wind_is_already_as_bad() -> None:
    assert Advisory.GUSTS not in check(wind_mph=36, gust_mph=40)


def test_gusts_flagged_when_sustained_wind_is_missing() -> None:
    assert Advisory.GUSTS in check(wind_mph=None, gust_mph=40)


def test_freezing_rain_at_32_f() -> None:
    assert Advisory.FREEZING_PRECIPITATION in check(temperature_f=32, rain_in_hr=0.05)


def test_no_freezing_advisory_without_rain_or_above_freezing() -> None:
    assert Advisory.FREEZING_PRECIPITATION not in check(temperature_f=20, rain_in_hr=0)
    assert Advisory.FREEZING_PRECIPITATION not in check(temperature_f=33, rain_in_hr=0.2)


def test_light_trailer_in_strong_wind() -> None:
    assert Advisory.LIGHT_TRAILER in check(load_lb=9_999, wind_mph=35)


@pytest.mark.parametrize(
    ("load_lb", "wind_mph"), [(10_000, 40), (2_000, 34.9)], ids=["not_light", "not_windy"]
)
def test_no_light_trailer_advisory(load_lb: float, wind_mph: float) -> None:
    assert Advisory.LIGHT_TRAILER not in check(load_lb=load_lb, wind_mph=wind_mph)


def test_low_confidence_beyond_36_hours() -> None:
    assert Advisory.LOW_CONFIDENCE not in check(lead_hours=36)
    assert Advisory.LOW_CONFIDENCE in check(lead_hours=36.5)


def test_missing_values_raise_no_advisory() -> None:
    nothing = {
        "wind_mph": None,
        "gust_mph": None,
        "wind_direction_deg": None,
        "rain_in_hr": None,
        "temperature_f": None,
    }
    assert check(load_lb=0, **nothing) == ()
