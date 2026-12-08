from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from services.domain.hour_selection import HourlySeries, conditions_at

DENVER = ZoneInfo("America/Denver")


def series(start: datetime, hours: int = 48) -> HourlySeries:
    """Every variable's value at index i is i, so the chosen hour is visible."""
    values = tuple(float(i) for i in range(hours))
    return HourlySeries(start, values, values, values, values, values, values, values)


DAY = series(datetime(2026, 1, 15, tzinfo=UTC))


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 1, 15, hour, minute, tzinfo=UTC)


@pytest.mark.parametrize(
    ("eta", "nearest", "ending"),
    [
        pytest.param(at(13, 20), 13, 14, id="13_20_nearest_13_totals_from_hour_ending_14"),
        pytest.param(at(13, 30), 14, 14, id="half_past_rounds_up"),
        pytest.param(at(14, 0), 14, 14, id="on_the_hour_uses_that_hour_for_both"),
        pytest.param(at(14, 1), 14, 15, id="just_after_the_hour_totals_move_on"),
    ],
)
def test_instantaneous_vs_preceding_hour_values(eta: datetime, nearest: int, ending: int) -> None:
    c = conditions_at(DAY, eta)
    assert (c.wind_mph, c.wind_direction_deg, c.temperature_f) == (nearest,) * 3
    assert (c.gust_mph, c.snow_in_hr) == (ending,) * 2
    assert c.rain_in_hr == 2 * ending  # rain + showers


def test_local_eta_is_matched_in_utc() -> None:
    eta = datetime(2026, 1, 15, 6, 20, tzinfo=DENVER)  # 13:20 UTC
    assert conditions_at(DAY, eta).wind_mph == 13


def test_dst_spring_forward_hour_is_not_shifted() -> None:
    day = series(datetime(2026, 3, 8, tzinfo=UTC))
    eta = datetime(2026, 3, 8, 3, 30, tzinfo=DENVER)  # MDT, 09:30 UTC
    assert conditions_at(day, eta).snow_in_hr == 10


def test_dst_fall_back_repeated_hour_gives_two_different_forecast_hours() -> None:
    day = series(datetime(2026, 11, 1, tzinfo=UTC))
    first = datetime(2026, 11, 1, 1, 15, tzinfo=DENVER, fold=0)  # MDT, 07:15 UTC
    second = datetime(2026, 11, 1, 1, 15, tzinfo=DENVER, fold=1)  # MST, 08:15 UTC
    assert conditions_at(day, first).wind_mph == 7
    assert conditions_at(day, second).wind_mph == 8


@pytest.mark.parametrize("eta", [at(0, 0).replace(day=14), at(0, 0).replace(day=18)])
def test_eta_outside_the_forecast_is_missing(eta: datetime) -> None:
    c = conditions_at(DAY, eta)
    assert (c.wind_mph, c.rain_in_hr, c.snow_in_hr) == (None, None, None)


def test_rain_is_unknown_when_showers_are_missing() -> None:
    values = (0.1, 0.1)
    s = HourlySeries(at(0), values, values, values, values, (None, None), values, values)
    assert conditions_at(s, at(1)).rain_in_hr is None
