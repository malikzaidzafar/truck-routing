"""NWS gridpoint forecasts turned into the same hourly series as Open-Meteo's."""

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
import respx
from django.core.cache import cache

from services.weather.nws import POINTS_URL, fetch_series, series_from_grid
from tests.support import fixture

GRID = fixture("nws/gridpoint_cys_84_23.json")["properties"]
# The recording's first hour, so re-recording the fixture never breaks these tests.
RECORDED_START = datetime.fromisoformat(GRID["windSpeed"]["values"][0]["validTime"].split("/")[0])
START = datetime(2026, 12, 7, 6, tzinfo=UTC)  # the synthetic grids below start here


def prop(uom: str, *values: tuple[str, float | None]) -> dict[str, Any]:
    return {"uom": uom, "values": [{"validTime": t, "value": v} for t, v in values]}


def grid(**overrides: dict[str, Any]) -> dict[str, Any]:
    calm = prop("wmoUnit:km_h-1", ("2026-12-07T06:00:00+00:00/PT6H", 0))
    base = {
        "windSpeed": calm,
        "windGust": calm,
        "windDirection": prop("wmoUnit:degree_(angle)", ("2026-12-07T06:00:00+00:00/PT6H", 270)),
        "quantitativePrecipitation": prop("wmoUnit:mm", ("2026-12-07T06:00:00+00:00/PT6H", 0)),
        "snowfallAmount": prop("wmoUnit:mm", ("2026-12-07T06:00:00+00:00/PT6H", 0)),
        "temperature": prop("wmoUnit:degC", ("2026-12-07T06:00:00+00:00/PT6H", 0)),
    }
    return base | overrides


def test_recorded_forecast_converts_to_us_units() -> None:
    series = series_from_grid(GRID, RECORDED_START, 24)
    first_wind_kmh = GRID["windSpeed"]["values"][0]["value"]
    assert series.wind_mph[0] == pytest.approx(first_wind_kmh * 0.621371)
    first_temp_c = GRID["temperature"]["values"][0]["value"]
    assert series.temperature_f[0] == pytest.approx(first_temp_c * 9 / 5 + 32)
    assert all(v is not None for v in series.wind_mph)


def test_six_hour_totals_spread_over_the_hours_they_end() -> None:
    six_hours = "2026-12-07T06:00:00+00:00/PT6H"
    series = series_from_grid(
        grid(quantitativePrecipitation=prop("wmoUnit:mm", (six_hours, 15.24))), START, 8
    )
    # 15.24 mm = 0.6 in over 6 h → 0.1 in/hr, stamped 07:00 through 12:00.
    assert series.rain_in[0] is None
    assert series.rain_in[1:7] == pytest.approx((0.1,) * 6)
    assert series.rain_in[7] is None
    assert series.showers_in[1] == 0.0


def test_instantaneous_values_hold_from_the_start_of_their_interval() -> None:
    two_hours = "2026-12-07T06:00:00+00:00/PT2H"
    series = series_from_grid(grid(windSpeed=prop("wmoUnit:km_h-1", (two_hours, 100))), START, 3)
    assert series.wind_mph[:2] == pytest.approx((62.1371, 62.1371))
    assert series.wind_mph[2] is None


def test_melted_snow_is_taken_out_of_rain() -> None:
    hour = "2026-12-07T06:00:00+00:00/PT1H"
    series = series_from_grid(
        grid(
            quantitativePrecipitation=prop("wmoUnit:mm", (hour, 5.08)),  # 0.2 in liquid
            snowfallAmount=prop("wmoUnit:mm", (hour, 25.4)),  # 1 in of snow ≈ 0.1 in liquid
        ),
        START,
        2,
    )
    assert series.snow_in[1] == pytest.approx(1.0)
    assert series.rain_in[1] == pytest.approx(0.1)


def test_day_long_intervals_and_odd_entries() -> None:
    series = series_from_grid(
        grid(
            windSpeed=prop(
                "wmoUnit:km_h-1",
                ("2026-12-07T06:00:00+00:00/P1D", 10),
                ("2026-12-07T06:00:00+00:00/garbage", 99),
                ("2026-12-07T06:00:00+00:00/PT1H", None),
            )
        ),
        START,
        25,
    )
    assert series.wind_mph[23] == pytest.approx(6.21371)
    assert series.wind_mph[24] is None


@respx.mock
def test_fetches_each_points_grid_once_and_caches_it() -> None:
    cache.clear()
    point = (41.3, -105.6)
    lookup = respx.get(POINTS_URL.format(lat=point[0], lon=point[1])).respond(
        json=fixture("nws/points_laramie.json")
    )
    forecast = respx.get("https://api.weather.gov/gridpoints/CYS/84,23").respond(
        json=fixture("nws/gridpoint_cys_84_23.json")
    )
    for _ in range(2):
        [series] = fetch_series([point], RECORDED_START, 24)
        assert series is not None and series.wind_mph[0] is not None
    assert lookup.call_count == forecast.call_count == 1
    cache.clear()


@respx.mock
def test_points_nws_cannot_serve_are_missing() -> None:
    cache.clear()
    respx.get(url__startswith="https://api.weather.gov/points/").mock(
        side_effect=[httpx.Response(404), httpx.Response(200, json={"properties": {}})]
    )
    assert fetch_series([(51.5, -0.1), (41.3, -105.6)], START, 24) == [None, None]
