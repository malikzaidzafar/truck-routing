"""The corridor heatmap: grid, 49 frames, and the same risk rules as the checkpoints."""

from datetime import timedelta
from typing import Any

import httpx
import pytest
import respx
from django.test import override_settings

from services.domain.geo import distance_mi
from services.infra.errors import NotFound, ValidationFailed
from services.planning.heatmap import FRAMES, evaluate_heatmap, prepare_heatmap
from services.planning.prepare import prepare_plan
from services.weather.openmeteo import PAID_URL
from tests.support import CALM, CHICAGO, DENVER, NOW, answers

WITH_TOMTOM = override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=1500, OPEN_METEO_API_KEY="")


def plan_id(cargo_lb: float = 25_000) -> str:
    prepared = prepare_plan(
        origin=CHICAGO,
        destination=DENVER,
        departure=NOW + timedelta(minutes=90),
        cargo_lb=cargo_lb,
        interval_mi=25,
    )
    return str(prepared.prepare_id)


@WITH_TOMTOM
def test_grid_hugs_the_routes_and_covers_48_hours(providers: respx.MockRouter) -> None:
    ready = prepare_heatmap(prepare_id=plan_id())
    request = ready.weather_request
    assert request is not None and ready.heatmap is None
    assert 50 < len(request.points) <= 300
    assert min(distance_mi(p, (CHICAGO["lat"], CHICAGO["lon"])) for p in request.points) < 25
    # Departure 13:30 → slider starts at 13:00; one extra hour each side for hourly totals.
    assert request.params["start_hour"] == "2026-12-08T12:00"
    assert request.params["end_hour"] == "2026-12-10T14:00"


@WITH_TOMTOM
def test_frames_score_every_point_and_hour_with_the_load_rules(
    providers: respx.MockRouter,
) -> None:
    prepare_id = plan_id(cargo_lb=42_000)
    request = prepare_heatmap(prepare_id=prepare_id).weather_request
    assert request is not None
    windy = request.points[0]

    def weather(point: tuple[float, float]) -> dict[str, float]:
        return CALM | {"wind_speed_10m": 40, "rain": 0.123} if point == windy else CALM

    heatmap = evaluate_heatmap(prepare_id=prepare_id, weather=answers(request, weather))
    size = len(heatmap.points)
    assert heatmap.hours == FRAMES
    assert len(heatmap.levels) == FRAMES * size
    assert heatmap.start == NOW.replace(hour=13)
    for hour in (0, 48):
        assert heatmap.levels[hour * size] == 3  # 40 mph over 40,000 lb is Severe
        assert heatmap.levels[hour * size + 1] == 0
    assert heatmap.wind_mph[0] == 40
    assert heatmap.rain_hundredths_in[0] == 12
    assert heatmap.snow_tenths_in[0] == 0


@WITH_TOMTOM
def test_missing_values_are_minus_one(providers: respx.MockRouter) -> None:
    prepare_id = plan_id()
    request = prepare_heatmap(prepare_id=prepare_id).weather_request
    assert request is not None
    raw = answers(request)
    raw[0]["hourly"]["wind_speed_10m"] = [None] * len(raw[0]["hourly"]["time"])
    heatmap = evaluate_heatmap(prepare_id=prepare_id, weather=raw)
    assert heatmap.levels[0] == -1 and heatmap.wind_mph[0] == -1


@WITH_TOMTOM
def test_heatmap_weather_is_validated(providers: respx.MockRouter) -> None:
    prepare_id = plan_id()
    prepare_heatmap(prepare_id=prepare_id)
    with pytest.raises(ValidationFailed):
        evaluate_heatmap(prepare_id=prepare_id, weather=[])


@pytest.mark.parametrize("prepare_id", ["0" * 24, "nope"])
def test_unknown_plans_have_no_heatmap(prepare_id: str) -> None:
    with pytest.raises(NotFound):
        prepare_heatmap(prepare_id=prepare_id)


@WITH_TOMTOM
def test_evaluating_before_preparing_is_not_found(providers: respx.MockRouter) -> None:
    with pytest.raises(NotFound, match="heatmap has expired"):
        evaluate_heatmap(prepare_id=plan_id(), weather=[])


def _answer_the_form(request: httpx.Request) -> httpx.Response:
    from urllib.parse import parse_qs

    from services.weather.openmeteo import WeatherRequest

    form = parse_qs(request.content.decode())
    lats, lons = form["latitude"][0].split(","), form["longitude"][0].split(",")
    asked = WeatherRequest(
        PAID_URL,
        {"start_hour": form["start_hour"][0], "end_hour": form["end_hour"][0]},
        tuple((float(a), float(b)) for a, b in zip(lats, lons, strict=True)),
    )
    body: Any = answers(asked)
    return httpx.Response(200, json=body if len(body) > 1 else body[0])


@override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=1500, OPEN_METEO_API_KEY="paid")
def test_paid_mode_returns_the_heatmap_at_once(providers: respx.MockRouter) -> None:
    providers.post(PAID_URL).mock(side_effect=_answer_the_form)
    ready = prepare_heatmap(prepare_id=plan_id())
    assert ready.weather_request is None
    assert ready.heatmap is not None
    assert set(ready.heatmap.levels) == {0}
