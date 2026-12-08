"""Open-Meteo parsing treats the browser's payload as untrusted input."""

import copy
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
import respx

from services.infra.errors import ForecastOutOfRange, ValidationFailed
from services.weather.openmeteo import (
    PAID_URL,
    WeatherRequest,
    fetch,
    parse_all,
    snap,
    weather_request,
)

RECORDED = json.loads(
    (Path(__file__).resolve().parent.parent / "fixtures/openmeteo/trip_window.json").read_text()
)
REQUEST = WeatherRequest(
    "https://api.open-meteo.com/v1/forecast",
    RECORDED["params"],
    ((41.9, -87.65), (41.3, -105.6)),
)


def answers() -> list[dict[str, Any]]:
    return copy.deepcopy(RECORDED["response"])


def test_snaps_to_the_lattice() -> None:
    assert snap((41.8781, -87.6298)) == (41.9, -87.65)
    assert snap((41.3114, -105.5911)) == (41.3, -105.6)


def test_request_covers_an_hour_either_side_of_the_trip() -> None:
    now = datetime(2026, 12, 7, 13, 40, tzinfo=UTC)
    request = weather_request([(41.9, -87.65)], now, now + timedelta(hours=20), now=now)
    assert request.params["start_hour"] == "2026-12-07T12:00"
    assert request.params["end_hour"] == "2026-12-08T10:00"
    assert request.params["temperature_unit"] == "fahrenheit"
    assert "snowfall" in request.params["hourly"]


def test_trips_ending_beyond_the_forecast_are_refused() -> None:
    now = datetime(2026, 12, 7, tzinfo=UTC)
    with pytest.raises(ForecastOutOfRange):
        weather_request([(0.0, 0.0)], now, now + timedelta(days=15, hours=1), now=now)


def test_parses_the_recorded_answer_in_request_order() -> None:
    series = parse_all(answers(), REQUEST)
    assert len(series) == 2
    start = datetime.fromisoformat(RECORDED["params"]["start_hour"]).replace(tzinfo=UTC)
    assert all(s.start == start for s in series)
    assert len(series[0].wind_mph) == len(RECORDED["response"][0]["hourly"]["time"])
    assert series[0].temperature_f == tuple(RECORDED["response"][0]["hourly"]["temperature_2m"])


def test_metric_answers_are_converted_by_their_units() -> None:
    raw = answers()
    raw[0]["hourly_units"]["snowfall"] = "cm"
    raw[0]["hourly"]["snowfall"] = [2.54] * len(raw[0]["hourly"]["time"])
    raw[0]["hourly_units"]["temperature_2m"] = "°C"
    raw[0]["hourly"]["temperature_2m"] = [0] * len(raw[0]["hourly"]["time"])
    series = parse_all(raw, REQUEST)[0]
    assert series.snow_in[0] == pytest.approx(1.0)
    assert series.temperature_f[0] == 32


def test_missing_values_stay_missing() -> None:
    raw = answers()
    raw[0]["hourly"]["rain"][3] = None
    assert parse_all(raw, REQUEST)[0].rain_in[3] is None


def _break(change: str) -> list[dict[str, Any]]:
    raw = answers()
    first = raw[0]
    hourly = first["hourly"]
    match change:
        case "not_a_list":
            return {"oops": 1}  # type: ignore[return-value]
        case "one_entry_short":
            return raw[:1]
        case "entry_not_object":
            raw[0] = "x"  # type: ignore[call-overload]
        case "no_units":
            del first["hourly_units"]
        case "wrong_start":
            hourly["time"][0] = "2020-01-01T00:00"
        case "hours_missing":
            hourly["time"] = hourly["time"][:-1]
        case "series_too_short":
            hourly["wind_speed_10m"] = hourly["wind_speed_10m"][:-1]
        case "variable_missing":
            del hourly["snowfall"]
        case "unknown_unit":
            first["hourly_units"]["wind_speed_10m"] = "furlongs/fortnight"
        case "text_value":
            hourly["rain"][0] = "lots"
        case "boolean_value":
            hourly["rain"][0] = True
        case "infinite_value":
            hourly["rain"][0] = float("inf")
        case "out_of_range":
            hourly["wind_speed_10m"][0] = 900
        case "time_not_text":
            hourly["time"][0] = 12
    return raw


@pytest.mark.parametrize(
    "change",
    [
        "not_a_list",
        "one_entry_short",
        "entry_not_object",
        "no_units",
        "wrong_start",
        "hours_missing",
        "series_too_short",
        "variable_missing",
        "unknown_unit",
        "text_value",
        "boolean_value",
        "infinite_value",
        "out_of_range",
        "time_not_text",
    ],
)
def test_untrusted_weather_is_rejected(change: str) -> None:
    with pytest.raises(ValidationFailed):
        parse_all(_break(change), REQUEST)


def _answer_each_point(request: httpx.Request) -> httpx.Response:
    form = parse_qs(request.content.decode())
    count = len(form["latitude"][0].split(","))
    one = RECORDED["response"][1]
    return httpx.Response(200, json=[one] * count if count > 1 else one)


@respx.mock
def test_paid_mode_fetches_in_batches_with_the_key() -> None:
    points = tuple((41.3, -105.6) for _ in range(201))
    route = respx.post(PAID_URL).mock(side_effect=_answer_each_point)
    series = fetch(WeatherRequest(REQUEST.url, REQUEST.params, points), api_key="secret")
    assert len(series) == 201  # a batch of 200, then a single location answered as an object
    assert route.call_count == 2
    assert parse_qs(route.calls[0].request.content.decode())["apikey"] == ["secret"]
