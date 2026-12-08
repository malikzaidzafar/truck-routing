"""The brief's risk table and load rules, edge by edge."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from services.domain.risk import Condition, assess, band, wind_cause
from services.domain.rules import LOAD_RULES, RAIN_IN_HR, SNOW_IN_HR, WIND_MPH
from services.domain.types import Conditions, Level

L, M, H, S, N = Level.LOW, Level.MODERATE, Level.HIGH, Level.SEVERE, Level.NO_TRAVEL


def calm(**overrides: float | None) -> Conditions:
    values: dict[str, float | None] = {
        "wind_mph": 5.0,
        "gust_mph": 8.0,
        "wind_direction_deg": 270.0,
        "rain_in_hr": 0.0,
        "snow_in_hr": 0.0,
        "temperature_f": 50.0,
    }
    return Conditions(**(values | overrides))


@pytest.mark.parametrize(
    ("mph", "level"),
    [
        pytest.param(0, L, id="wind_0_is_low"),
        pytest.param(24.99, L, id="wind_24_99_is_low"),
        pytest.param(25, M, id="wind_exactly_25_is_moderate"),
        pytest.param(34.99, M, id="wind_34_99_is_moderate"),
        pytest.param(35, H, id="wind_exactly_35_is_high"),
        pytest.param(44.99, H, id="wind_44_99_is_high"),
        pytest.param(45, S, id="wind_exactly_45_is_severe"),
        pytest.param(54.99, S, id="wind_54_99_is_severe"),
        pytest.param(55, N, id="wind_exactly_55_is_no_travel"),
        pytest.param(90, N, id="wind_90_is_no_travel"),
    ],
)
def test_wind_bands(mph: float, level: Level) -> None:
    assert band(mph, WIND_MPH) is level


@pytest.mark.parametrize(
    ("in_hr", "level"),
    [
        pytest.param(0.0999, L, id="rain_0_0999_is_low"),
        pytest.param(0.10, M, id="rain_exactly_0_10_is_moderate"),
        pytest.param(0.2499, M, id="rain_0_2499_is_moderate"),
        pytest.param(0.25, H, id="rain_exactly_0_25_is_high"),
        pytest.param(0.4999, H, id="rain_0_4999_is_high"),
        pytest.param(0.50, S, id="rain_exactly_0_50_is_severe"),
        pytest.param(1.00, S, id="rain_exactly_1_00_is_severe_not_no_travel"),
        pytest.param(1.0001, N, id="rain_1_0001_is_no_travel"),
    ],
)
def test_rain_bands(in_hr: float, level: Level) -> None:
    assert band(in_hr, RAIN_IN_HR) is level


@pytest.mark.parametrize(
    ("in_hr", "level"),
    [
        pytest.param(0.49, L, id="snow_0_49_is_low"),
        pytest.param(0.5, M, id="snow_exactly_0_5_is_moderate"),
        pytest.param(0.99, M, id="snow_0_99_is_moderate"),
        pytest.param(1.0, H, id="snow_exactly_1_0_is_high"),
        pytest.param(1.99, H, id="snow_1_99_is_high"),
        pytest.param(2.0, S, id="snow_exactly_2_0_is_severe"),
        pytest.param(3.0, S, id="snow_exactly_3_0_is_severe_not_no_travel"),
        pytest.param(3.01, N, id="snow_3_01_is_no_travel"),
    ],
)
def test_snow_bands(in_hr: float, level: Level) -> None:
    assert band(in_hr, SNOW_IN_HR) is level


@pytest.mark.parametrize(
    ("mph", "load_lb", "level"),
    [
        pytest.param(50, 30_000, S, id="wind_45_54_load_exactly_30000_stays_severe"),
        pytest.param(50, 30_001, N, id="wind_45_54_load_30001_is_no_travel"),
        pytest.param(45, 30_001, N, id="wind_exactly_45_load_30001_is_no_travel"),
        pytest.param(54.99, 30_001, N, id="wind_54_99_load_30001_is_no_travel"),
        pytest.param(44.99, 30_001, H, id="wind_44_99_load_30001_not_in_no_travel_rule"),
        pytest.param(40, 40_000, H, id="wind_35_44_load_exactly_40000_stays_high"),
        pytest.param(40, 40_001, S, id="wind_35_44_load_40001_is_severe"),
        pytest.param(35, 40_001, S, id="wind_exactly_35_load_40001_is_severe"),
        pytest.param(34.99, 50_000, M, id="wind_34_99_heavy_load_not_in_severe_rule"),
        pytest.param(55, 0, N, id="wind_55_empty_truck_is_no_travel"),
        pytest.param(50, 0, S, id="wind_45_54_empty_truck_is_severe"),
    ],
)
def test_load_rules(mph: float, load_lb: float, level: Level) -> None:
    assert wind_cause(mph, load_lb).level is level


def test_load_rule_is_named_as_the_cause() -> None:
    cause = wind_cause(38, 42_000)
    assert cause.level is S
    assert cause.load_rule is LOAD_RULES[1]


def test_no_load_rule_named_when_the_band_decides() -> None:
    assert wind_cause(38, 10_000).load_rule is None


def test_checkpoint_takes_the_worst_condition_and_names_it() -> None:
    result = assess(calm(wind_mph=30, rain_in_hr=0.3, snow_in_hr=0.0), load_lb=0)
    assert result.level is H
    assert [c.condition for c in result.causes] == [Condition.RAIN]


def test_ties_name_every_condition_at_the_worst_level() -> None:
    result = assess(calm(wind_mph=40, snow_in_hr=1.5), load_lb=0)
    assert result.level is H
    assert {c.condition for c in result.causes} == {Condition.WIND, Condition.SNOW}


def test_load_raises_the_checkpoint_level() -> None:
    assert assess(calm(wind_mph=48), load_lb=35_000).level is N


@pytest.mark.parametrize("missing", ["wind_mph", "rain_in_hr", "snow_in_hr"])
def test_missing_value_is_unknown_never_low(missing: str) -> None:
    result = assess(calm(**{missing: None}), load_lb=0)
    assert result.level is None
    assert result.causes == ()


def test_known_no_travel_stands_when_other_values_are_missing() -> None:
    result = assess(calm(wind_mph=None, snow_in_hr=None, rain_in_hr=1.5), load_lb=0)
    assert result.level is N


def test_everything_missing_is_unknown() -> None:
    nothing = calm(wind_mph=None, rain_in_hr=None, snow_in_hr=None)
    assert assess(nothing, load_lb=0).level is None


def test_gust_and_temperature_do_not_change_the_level() -> None:
    assert assess(calm(gust_mph=70, temperature_f=-20), load_lb=0).level is L


speeds = st.floats(min_value=0, max_value=120, allow_nan=False)
loads = st.floats(min_value=0, max_value=50_000, allow_nan=False)


@given(a=speeds, b=speeds, load=loads)
def test_more_wind_never_lowers_the_level(a: float, b: float, load: float) -> None:
    low, high = sorted((a, b))
    assert wind_cause(low, load).level <= wind_cause(high, load).level


@given(mph=speeds, a=loads, b=loads)
def test_more_load_never_lowers_the_level(mph: float, a: float, b: float) -> None:
    light, heavy = sorted((a, b))
    assert wind_cause(mph, light).level <= wind_cause(mph, heavy).level
