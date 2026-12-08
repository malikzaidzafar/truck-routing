from datetime import UTC, datetime, timedelta

import pytest

from services.weather.scenario import (
    CALM_TEMPERATURE_F,
    CALM_WIND_MPH,
    Storm,
    scenario_series,
)

ANCHOR = datetime(2026, 12, 9, 13, 0, tzinfo=UTC)
STORM = Storm(
    track=((0, 40.0, -100.0), (10, 40.0, -98.0)),
    core_mi=20,
    edge_mi=40,
    wind_mph=50,
    gust_mph=70,
    wind_direction_deg=200,
    snow_in=2.0,
    temperature_f=20,
    ramp_h=2,
)


def test_the_centre_moves_along_its_track_and_holds_at_the_ends() -> None:
    assert STORM.centre(-5) == (40.0, -100.0)
    assert STORM.centre(5) == (40.0, -99.0)
    assert STORM.centre(50) == (40.0, -98.0)


def test_full_strength_in_the_core_fading_to_calm_at_the_edge() -> None:
    assert STORM.strength((40.0, -99.0), 5) == 1
    # About 30 mi north of the centre: halfway from core to edge.
    assert STORM.strength((40.0 + 30 / 69.0, -99.0), 5) == pytest.approx(0.5, abs=0.01)
    assert STORM.strength((41.0, -99.0), 5) == 0


def test_strength_builds_and_fades_over_the_ramp() -> None:
    assert STORM.strength((40.0, -100.0), 1) == pytest.approx(0.5)
    assert STORM.strength((40.0, -98.0), 9.5) == pytest.approx(0.25)
    assert STORM.strength((40.0, -100.0), -1) == 0


@pytest.mark.parametrize(
    "make",
    [
        lambda: Storm(track=(), core_mi=1, edge_mi=2),
        lambda: Storm(track=((1, 0, 0), (1, 0, 0)), core_mi=1, edge_mi=2),
        lambda: Storm(track=((0, 0, 0),), core_mi=3, edge_mi=2),
        lambda: Storm(track=((0, 0, 0),), core_mi=1, edge_mi=2, ramp_h=0),
    ],
)
def test_invalid_storms_are_rejected(make: object) -> None:
    with pytest.raises(ValueError):
        make()  # type: ignore[operator]


def test_series_are_calm_outside_storms_and_take_the_strongest_inside() -> None:
    gentle = Storm(track=((0, 40.0, -99.0), (10, 40.0, -99.0)), core_mi=50, edge_mi=60, snow_in=0.5)
    far, inside = (45.0, -90.0), (40.0, -99.0)
    calm, stormy = scenario_series([STORM, gentle], ANCHOR, [far, inside], ANCHOR, 12)
    assert set(calm.wind_mph) == {CALM_WIND_MPH} and set(calm.snow_in) == {0}
    assert set(calm.temperature_f) == {CALM_TEMPERATURE_F}
    # Hour 5: STORM is centred here at full strength; the gentle storm's snow is weaker.
    assert stormy.start == ANCHOR
    assert (stormy.wind_mph[5], stormy.gust_mph[5], stormy.snow_in[5]) == (50, 70, 2.0)
    assert (stormy.wind_direction_deg[5], stormy.temperature_f[5]) == (200, 20)
    assert stormy.showers_in[5] == 0 and stormy.rain_in[5] == 0
    # Hour 11: STORM is over; the gentle one is too, so calm again.
    assert stormy.snow_in[11] == 0


def test_series_start_wherever_the_request_starts() -> None:
    later = ANCHOR + timedelta(hours=4)
    (one,) = scenario_series([STORM], ANCHOR, [(40.0, -99.0)], later, 2)
    assert one.start == later and one.snow_in[1] == 2.0  # hour 5 after the anchor
