"""The demo scenarios: each tells its story with no API keys and no network."""

from collections.abc import Iterator
from datetime import timedelta

import pytest
import respx
from django.test import Client, override_settings

from services.domain.ranking import Outcome
from services.infra.errors import ValidationFailed
from services.planning.heatmap import FRAMES, prepare_heatmap
from services.planning.models import Notice, Plan, ScheduleKind, WeatherSource
from services.planning.prepare import prepare_plan
from services.planning.scenarios import SCENARIOS, list_scenarios
from tests.support import NOW

NO_KEYS = override_settings(TOMTOM_API_KEY="", OPEN_METEO_API_KEY="")


@pytest.fixture(autouse=True)
def _offline() -> Iterator[respx.MockRouter]:
    """No routes mocked: any outbound request fails the test."""
    with NO_KEYS, respx.mock(assert_all_called=False) as mock:
        yield mock
        assert not mock.calls


def plan(scenario_id: str, delay: timedelta = timedelta(0)) -> Plan:
    card = next(c for c in list_scenarios() if c.id == scenario_id)
    prepared = prepare_plan(
        origin={},
        destination={},
        departure=card.departure + delay,
        cargo_lb=card.cargo_lb,
        interval_mi=card.interval_mi,
        scenario=card.id,
    )
    assert prepared.weather_request is None and prepared.plan is not None
    return prepared.plan


def test_every_scenario_departs_tomorrow_at_06_00_at_its_origin() -> None:
    cards = list_scenarios()
    assert [c.id for c in cards] == [s.id for s in SCENARIOS]
    for card in cards:
        assert card.departure.utcoffset() is not None
        assert (
            card.departure.hour == 6 and card.departure.date() == (NOW + timedelta(days=1)).date()
        )
        assert card.origin.timezone.startswith("America/")


@pytest.mark.parametrize("scenario", [s.id for s in SCENARIOS])
def test_scenarios_are_labelled_simulated(scenario: str) -> None:
    result = plan(scenario)
    assert result.weather_source is WeatherSource.SIMULATED
    assert Notice.SIMULATED_WEATHER in result.notices
    assert Notice.ROUTING_FALLBACK not in result.notices
    assert len(result.routes) == 3


def test_wyoming_wind_load_rule_sends_the_truck_north() -> None:
    """40 mph with 42,000 lb is Severe (brief: "35–44 mph + >40,000 lb → Severe")."""
    result = plan("wyoming-wind")
    windy = [c for r in result.routes for c in r.checkpoints if c.causes and c.causes[0].load_rule]
    assert windy
    recommended = next(r for r in result.routes if r.id == result.ranking.recommended)
    assert recommended.miles_by_level.severe == 0
    assert all(r.miles_by_level.severe > 0 for r in result.routes if r is not recommended)


def test_rest_stop_dodges_the_storm_on_the_recommended_route() -> None:
    result = plan("rest-dodges-storm")
    route = next(r for r in result.routes if r.id == result.ranking.recommended)
    planned, to_limit, continuous = route.alternatives
    assert planned.kind is ScheduleKind.PLANNED and planned.miles_by_level.severe == 0
    assert to_limit.miles_by_level.severe > 0 and continuous.miles_by_level.severe > 0
    assert any(stop.extra_s > 0 for stop in route.stops)


def test_lake_effect_snow_favours_the_inland_route() -> None:
    result = plan("lake-effect-snow")
    severe = {r.id: r.miles_by_level.severe for r in result.routes}
    assert severe[result.ranking.recommended or ""] == min(severe.values())
    assert max(severe.values()) > min(severe.values())


def test_everything_blocked_offers_a_later_departure_that_works() -> None:
    result = plan("everything-blocked")
    assert result.ranking.outcome is Outcome.ALL_BLOCKED
    later = result.later_departure
    assert later is not None
    replanned = plan("everything-blocked", timedelta(seconds=later.delay_seconds))
    assert replanned.ranking.outcome is not Outcome.ALL_BLOCKED


def test_scenario_heatmap_is_ready_at_once() -> None:
    card = list_scenarios()[0]
    prepared = prepare_plan(
        origin={},
        destination={},
        departure=card.departure,
        cargo_lb=card.cargo_lb,
        interval_mi=card.interval_mi,
        scenario=card.id,
    )
    ready = prepare_heatmap(prepare_id=prepared.prepare_id)
    assert ready.weather_request is None and ready.heatmap is not None
    assert ready.heatmap.hours == FRAMES
    assert max(ready.heatmap.levels) >= 3  # the storm shows on the map


def test_unknown_scenarios_name_the_field() -> None:
    with pytest.raises(ValidationFailed) as caught:
        prepare_plan(
            origin={},
            destination={},
            departure=NOW + timedelta(hours=1),
            cargo_lb=0,
            interval_mi=25,
            scenario="nope",
        )
    assert caught.value.details == {"field": "scenario"}


def test_scenarios_over_http(client: Client) -> None:
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [s.id for s in SCENARIOS]
    first = listed[0]
    body = {
        "origin": first["origin"],
        "destination": first["destination"],
        "departure": first["departure"],
        "cargo_lb": first["cargo_lb"],
        "interval_mi": first["interval_mi"],
        "scenario": first["id"],
    }
    answer = client.post("/api/plan/prepare", body, content_type="application/json").json()
    assert answer["weather_request"] is None
    assert answer["plan"]["weather_source"] == "simulated"
