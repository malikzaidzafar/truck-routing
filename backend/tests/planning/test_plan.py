"""Prepare and evaluate, end to end on recorded routes and synthetic weather."""

import math
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
import respx
from django.test import override_settings

from services.domain.advisories import Advisory
from services.domain.hos import Activity
from services.domain.ranking import Criterion, Group, Outcome
from services.domain.risk import Condition
from services.domain.types import Level
from services.infra.errors import NoRoute, NotFound, ValidationFailed
from services.planning.evaluate import evaluate_plan
from services.planning.models import Notice, ScheduleKind, WeatherSource
from services.planning.prepare import prepare_plan
from services.weather.openmeteo import PAID_URL, WeatherRequest
from tests.support import CALM, CHICAGO, DENVER, NOW, answers, fixture

WITH_TOMTOM = override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=1500, OPEN_METEO_API_KEY="")
NO_KEYS = override_settings(TOMTOM_API_KEY="", OPEN_METEO_API_KEY="")


def prepare(**changes: Any) -> Any:
    trip: dict[str, Any] = {
        "origin": CHICAGO,
        "destination": DENVER,
        "departure": NOW + timedelta(hours=1),
        "cargo_lb": 25_000,
        "interval_mi": 25,
    }
    return prepare_plan(**(trip | changes))


@WITH_TOMTOM
def test_chicago_to_denver_has_three_distinct_routes_with_checkpoints(
    providers: respx.MockRouter,
) -> None:
    prepared = prepare()
    assert [r.id for r in prepared.routes] == ["A", "B", "C"]
    for route in prepared.routes:
        sites = route.sites
        assert len(sites) == math.ceil(route.route.length_mi / 25) + 1
        assert sites[0].mile == 0 and sites[-1].mile == route.route.length_mi
        assert sum(s.covered_mi for s in sites) == pytest.approx(route.route.length_mi)
        assert len(route.geometry) <= 1500
    assert sites[0].timezone == "America/Chicago" and sites[-1].timezone == "America/Denver"
    assert prepared.plan is None  # free mode: the browser fetches the weather
    request = prepared.weather_request
    assert len(request.points) < sum(len(r.sites) for r in prepared.routes)  # shared cells
    assert request.params["start_hour"] == "2026-12-08T12:00"
    # Room past the slowest arrival for rests moved and lengthened, and a later departure.
    end = datetime.fromisoformat(request.params["end_hour"]).replace(tzinfo=UTC)
    assert end >= NOW + timedelta(hours=1, days=1) + timedelta(hours=12 + 2 * 12)


@WITH_TOMTOM
def test_identical_requests_reuse_the_routes_and_interval_changes_do_too(
    providers: respx.MockRouter,
) -> None:
    first = prepare()
    assert prepare().prepare_id == first.prepare_id
    finer = prepare(interval_mi=10)
    assert finer.prepare_id != first.prepare_id
    assert len(finer.routes[0].sites) > len(first.routes[0].sites)
    assert providers["tomtom"].call_count == 1


def test_without_a_tomtom_key_osrm_and_detours_are_used(providers: respx.MockRouter) -> None:
    with NO_KEYS:
        prepared = prepare()
    assert providers["tomtom"].call_count == 0
    assert providers["osrm"].call_count == 5  # the request, then four detours
    plan = evaluate(prepared)
    # The recorded detours answer with the same two routes, so only two remain.
    assert len(plan.routes) == 2
    assert Notice.ROUTING_FALLBACK in plan.notices
    assert Notice.FEWER_ROUTES in plan.notices


@WITH_TOMTOM
def test_a_failing_tomtom_hands_over_to_osrm(providers: respx.MockRouter) -> None:
    providers["tomtom"].mock(return_value=httpx.Response(503))
    assert prepare().routes[0].route.provider == "osrm"


@override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=4, OPEN_METEO_API_KEY="")
def test_tomtom_budget_spent_means_osrm(providers: respx.MockRouter) -> None:
    assert prepare().routes[0].route.provider == "osrm"
    assert providers["tomtom"].call_count == 0


@WITH_TOMTOM
def test_no_route_is_reported_not_retried_elsewhere(providers: respx.MockRouter) -> None:
    providers["tomtom"].mock(return_value=httpx.Response(400, json=fixture("tomtom/no_route.json")))
    with pytest.raises(NoRoute):
        prepare(origin={"label": "Honolulu, HI", "lat": 21.3069, "lon": -157.8583})
    assert providers["osrm"].call_count == 0


@WITH_TOMTOM
def test_osrm_failing_too_reports_the_failure(providers: respx.MockRouter) -> None:
    providers["tomtom"].mock(return_value=httpx.Response(503))
    providers["osrm"].mock(return_value=httpx.Response(503))
    with pytest.raises(Exception, match="osrm answered 503"):
        prepare()


@WITH_TOMTOM
def test_an_empty_answer_is_no_route(providers: respx.MockRouter) -> None:
    providers["tomtom"].mock(return_value=httpx.Response(200, json={"routes": []}))
    with pytest.raises(NoRoute):
        prepare()


def test_invalid_trips_are_refused_before_routing(providers: respx.MockRouter) -> None:
    with pytest.raises(ValidationFailed):
        prepare(cargo_lb=60_000)
    assert providers["tomtom"].call_count == providers["osrm"].call_count == 0


@WITH_TOMTOM
def test_heavy_load_is_flagged(providers: respx.MockRouter) -> None:
    plan = evaluate(prepare(cargo_lb=46_000))
    assert Notice.OVER_GROSS_LIMIT in plan.notices


def evaluate(prepared: Any, weather: Any = None, use_weather: bool = True) -> Any:
    request = prepared.weather_request
    payload = (weather or answers(request)) if use_weather else None
    return evaluate_plan(prepare_id=prepared.prepare_id, weather=payload)


@WITH_TOMTOM
def test_calm_weather_recommends_the_fastest_route(providers: respx.MockRouter) -> None:
    plan = evaluate(prepare())
    assert plan.ranking.outcome is Outcome.RECOMMENDED
    assert plan.ranking.recommended == "A"
    assert {c.criterion for c in plan.ranking.why} == {Criterion.TRAVEL_TIME}
    route = plan.routes[0]
    assert route.miles_by_level.low == pytest.approx(route.length_mi)
    assert route.arrival == NOW + timedelta(hours=1, seconds=route.total_seconds)
    assert plan.weather_source is WeatherSource.BROWSER
    assert set(plan.timings_ms) == {"routing", "weather", "scoring"}


@WITH_TOMTOM
def test_eta_includes_the_hours_of_service_stops(providers: respx.MockRouter) -> None:
    """A fresh driver on a ~15 h drive must stop for 10 h; driving to the limit first
    breaks after 8 h and rests after 11 h of driving."""
    route = evaluate(prepare()).routes[0]
    stopped = sum((s.end - s.start).total_seconds() for s in route.stops)
    assert route.total_seconds == pytest.approx(route.driving_seconds + stopped)
    assert Activity.REST_10 in [stop.activity for stop in route.stops]
    assert route.checkpoints[-1].eta == route.arrival
    planned, to_limit, continuous = route.alternatives
    assert (planned.kind, to_limit.kind, continuous.kind) == (
        ScheduleKind.PLANNED,
        ScheduleKind.DRIVE_TO_LIMIT,
        ScheduleKind.CONTINUOUS,
    )
    assert continuous.total_seconds == route.driving_seconds
    # Calm weather: resting at 8 h instead of breaking then resting at 11 h is as safe
    # and saves the 30-minute break.
    assert planned.total_seconds == to_limit.total_seconds - 1800
    assert route.stops[0].activity is Activity.REST_10
    assert route.stops[0].earlier_s == 3 * 3600  # of the 3 h of driving left at 8 h


@WITH_TOMTOM
def test_driver_hours_already_used_bring_the_rest_forward(providers: respx.MockRouter) -> None:
    driver = {"driven_h": 10, "on_duty_h": 11, "cycle_h": 40}
    route = evaluate(prepare(driver=driver)).routes[0]
    # 1 h of driving remains (and the break is due), so the first rest comes at once.
    departure = NOW + timedelta(hours=1)
    rest = next(s for s in route.stops if s.activity is Activity.REST_10)
    assert rest.start - departure <= timedelta(hours=1.5)
    to_limit = route.alternatives[1]
    assert to_limit.total_seconds > route.driving_seconds + 10 * 3600


def test_negative_driver_hours_name_the_field(providers: respx.MockRouter) -> None:
    with pytest.raises(ValidationFailed) as caught:
        prepare(driver={"driven_h": -1, "on_duty_h": 0, "cycle_h": 0})
    assert caught.value.details == {"field": "driver"}


@WITH_TOMTOM
def test_wind_on_the_fastest_route_moves_the_recommendation(providers: respx.MockRouter) -> None:
    prepared = prepare(cargo_lb=42_000)
    a_cells = {prepared.weather_request.points[s.weather_index] for s in prepared.routes[0].sites}
    b_cells = {prepared.weather_request.points[s.weather_index] for s in prepared.routes[1].sites}
    windy_only_on_a = a_cells - b_cells

    def weather(point: tuple[float, float]) -> dict[str, float]:
        return CALM | {"wind_speed_10m": 40} if point in windy_only_on_a else CALM

    plan = evaluate(prepared, answers(prepared.weather_request, weather))
    a = plan.routes[0]
    windy = [c for c in a.checkpoints if c.level is not None and c.level > 0]
    assert windy and all(c.causes[0].condition is Condition.WIND for c in windy)
    assert windy[0].causes[0].load_rule is not None  # 40 mph with 42,000 lb is Severe
    assert plan.ranking.recommended != "A"
    assert plan.ranking.why[-1].criterion is Criterion.SEVERE_MILES


@WITH_TOMTOM
def test_when_every_route_is_blocked_the_earliest_unblocked_departure_is_suggested(
    providers: respx.MockRouter,
) -> None:
    """ARCHITECTURE §5.5: departures up to 12 h later, in 1 h steps, when all are blocked.
    60 mph wind (No Travel) everywhere until 17:00; the trip leaves at 13:00."""
    clears = NOW + timedelta(hours=5)

    def hourly(time: datetime) -> dict[str, float]:
        return CALM | {"wind_speed_10m": 60} if time < clears else CALM

    prepared = prepare()
    plan = evaluate(prepared, answers(prepared.weather_request, hourly=hourly))
    assert plan.ranking.outcome is Outcome.ALL_BLOCKED
    later = plan.later_departure
    assert later is not None
    assert later.departure == clears and later.delay_seconds == 4 * 3600
    assert later.route_id in {r.id for r in plan.routes}


@WITH_TOMTOM
def test_a_rest_in_high_wind_carries_the_parked_advisory(providers: respx.MockRouter) -> None:
    """ARCHITECTURE §5.6: "Parked in severe weather": a rest location is High or worse
    during the rest. 38 mph everywhere is High; it never changes a level or the ranking."""
    prepared = prepare()
    plan = evaluate(
        prepared, answers(prepared.weather_request, lambda _: CALM | {"wind_speed_10m": 38})
    )
    rest = next(s for s in plan.routes[0].stops if s.activity is Activity.REST_10)
    assert rest.level == Level.HIGH
    assert rest.advisories == (Advisory.PARKED_IN_SEVERE,)
    breaks = [s for s in plan.routes[0].stops if s.activity is Activity.BREAK_30]
    assert all(s.level is None and s.advisories == () for s in breaks)


@WITH_TOMTOM
def test_a_storm_that_never_clears_has_no_later_departure(providers: respx.MockRouter) -> None:
    prepared = prepare()
    stormy = answers(prepared.weather_request, lambda _: CALM | {"wind_speed_10m": 60})
    plan = evaluate(prepared, stormy)
    assert plan.ranking.outcome is Outcome.ALL_BLOCKED
    assert plan.later_departure is None


@WITH_TOMTOM
def test_no_weather_means_unknown_and_no_recommendation(providers: respx.MockRouter) -> None:
    plan = evaluate(prepare(), use_weather=False)
    assert all(r.group is Group.INSUFFICIENT_DATA for r in plan.routes)
    assert plan.ranking.outcome is Outcome.INSUFFICIENT_DATA
    assert plan.ranking.recommended is None
    assert Notice.WEATHER_UNAVAILABLE in plan.notices
    assert plan.weather_source is WeatherSource.NONE


@WITH_TOMTOM
def test_malformed_weather_is_refused(providers: respx.MockRouter) -> None:
    with pytest.raises(ValidationFailed):
        evaluate(prepare(), weather=[{"nope": 1}])


@pytest.mark.parametrize("prepare_id", ["0" * 24, "../../etc", "ABC"])
def test_unknown_or_malformed_ids_are_not_found(prepare_id: str) -> None:
    with pytest.raises(NotFound):
        evaluate_plan(prepare_id=prepare_id, weather=None)


def _answer_the_form(request: httpx.Request) -> httpx.Response:
    """Paid mode posts the same request the browser would; answer every point in it."""
    form = parse_qs(request.content.decode())
    lats, lons = form["latitude"][0].split(","), form["longitude"][0].split(",")
    asked = WeatherRequest(
        PAID_URL,
        {"start_hour": form["start_hour"][0], "end_hour": form["end_hour"][0]},
        tuple((float(a), float(b)) for a, b in zip(lats, lons, strict=True)),
    )
    return httpx.Response(200, json=answers(asked))


@override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=1500, OPEN_METEO_API_KEY="paid")
def test_paid_mode_returns_the_plan_at_once(providers: respx.MockRouter) -> None:
    paid = providers.post(PAID_URL).mock(side_effect=_answer_the_form)
    prepared = prepare()
    assert parse_qs(paid.calls.last.request.content.decode())["apikey"] == ["paid"]
    assert prepared.weather_request is None
    assert prepared.plan is not None
    assert prepared.plan.weather_source is WeatherSource.SERVER
    assert prepared.plan.ranking.recommended == "A"
    assert set(prepared.plan.timings_ms) == {"routing", "weather", "scoring"}


@WITH_TOMTOM
def test_without_browser_weather_nws_fills_in(providers: respx.MockRouter) -> None:
    providers["nws"].mock(
        side_effect=lambda request: httpx.Response(
            200,
            json=fixture("nws/points_laramie.json")
            if "/points/" in str(request.url)
            else _nws_calm_grid(),
        )
    )
    plan = evaluate(prepare(), use_weather=False)
    assert plan.weather_source is WeatherSource.NWS
    assert Notice.WEATHER_FALLBACK in plan.notices
    assert plan.ranking.outcome is Outcome.RECOMMENDED


def _nws_calm_grid() -> dict[str, Any]:
    week = "2026-12-08T00:00:00+00:00/P7D"
    zero = {"uom": "wmoUnit:mm", "values": [{"validTime": week, "value": 0}]}
    return {
        "properties": {
            "windSpeed": {"uom": "wmoUnit:km_h-1", "values": [{"validTime": week, "value": 10}]},
            "windGust": {"uom": "wmoUnit:km_h-1", "values": [{"validTime": week, "value": 20}]},
            "windDirection": {
                "uom": "wmoUnit:degree_(angle)",
                "values": [{"validTime": week, "value": 270}],
            },
            "quantitativePrecipitation": zero,
            "snowfallAmount": zero,
            "temperature": {"uom": "wmoUnit:degC", "values": [{"validTime": week, "value": 5}]},
        }
    }
