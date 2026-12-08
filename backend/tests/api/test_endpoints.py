"""The HTTP surface: shapes, and one test per error code in the envelope."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import httpx
import pytest
import respx
from django.test import Client, override_settings

from api.throttles import SuggestThrottle
from services.weather.openmeteo import WeatherRequest
from tests.support import CHICAGO, DENVER, NOW, answers, fixture

pytestmark = pytest.mark.usefixtures("frozen_and_clean")

WITH_TOMTOM = override_settings(TOMTOM_API_KEY="k", TOMTOM_DAILY_LIMIT=1500, OPEN_METEO_API_KEY="")
TRIP = {
    "origin": CHICAGO,
    "destination": DENVER,
    "departure": (NOW + timedelta(hours=1)).isoformat(),
    "cargo_lb": 25_000,
    "interval_mi": 25,
}


def post(client: Client, path: str, body: Any) -> Any:
    return client.post(path, body, content_type="application/json")


def error(response: Any) -> dict[str, Any]:
    body: dict[str, Any] = response.json()["error"]
    assert set(body) == {"code", "message", "details"}
    return body


@WITH_TOMTOM
def test_prepare_then_evaluate_over_http(client: Client, providers: respx.MockRouter) -> None:
    prepared = post(client, "/api/plan/prepare", TRIP)
    assert prepared.status_code == 200
    body = prepared.json()
    assert [r["id"] for r in body["routes"]] == ["A", "B", "C"]
    assert body["plan"] is None
    request = body["weather_request"]
    assert request["batch_size"] == 200

    weather = answers(
        WeatherRequest(request["url"], request["params"], tuple(map(tuple, request["points"])))
    )
    plan = post(
        client, "/api/plan/evaluate", {"prepare_id": body["prepare_id"], "weather": weather}
    )
    assert plan.status_code == 200
    result = plan.json()
    assert result["ranking"]["recommended"] == "A"
    assert result["routes"][0]["group"] == "assessed"
    checkpoint = result["routes"][0]["checkpoints"][0]
    assert checkpoint["level"] == 0 and checkpoint["causes"][0]["load_rule"] is None
    assert result["trip"]["gross_weight_lb"] == 60_000


def test_missing_fields_are_validation_errors(client: Client) -> None:
    response = post(client, "/api/plan/prepare", {"origin": CHICAGO})
    assert response.status_code == 400
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert "destination" in error(response)["details"]["fields"]


def test_business_rules_name_the_field(client: Client, providers: respx.MockRouter) -> None:
    response = post(client, "/api/plan/prepare", TRIP | {"cargo_lb": 60_000})
    assert response.status_code == 400
    assert error(response)["details"] == {"field": "cargo_lb"}


def test_malformed_json_is_a_client_error(client: Client) -> None:
    response = client.post("/api/plan/prepare", "{", content_type="application/json")
    assert response.status_code == 400
    assert error(response)["code"] == "PARSE_ERROR"


def test_wrong_method_is_reported_in_the_envelope(client: Client) -> None:
    response = client.get("/api/plan/prepare")
    assert response.status_code == 405
    assert error(response)["code"] == "METHOD_NOT_ALLOWED"


@WITH_TOMTOM
def test_no_route_is_422(client: Client, providers: respx.MockRouter) -> None:
    providers["tomtom"].mock(return_value=httpx.Response(400, json=fixture("tomtom/no_route.json")))
    response = post(client, "/api/plan/prepare", TRIP)
    assert response.status_code == 422
    assert error(response)["code"] == "NO_ROUTE"


def test_expired_plan_is_404(client: Client) -> None:
    response = post(client, "/api/plan/evaluate", {"prepare_id": "0" * 24, "weather": None})
    assert response.status_code == 404
    assert error(response)["code"] == "NOT_FOUND"


@WITH_TOMTOM
@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        (httpx.Response(503), 502, "UPSTREAM_ERROR"),
        (httpx.ConnectTimeout("slow"), 504, "UPSTREAM_TIMEOUT"),
    ],
)
def test_providers_down_map_to_gateway_errors(
    client: Client, providers: respx.MockRouter, failure: Any, status: int, code: str
) -> None:
    for name in ("tomtom", "osrm"):
        providers[name].mock(side_effect=[failure] * 20)
    response = post(client, "/api/plan/prepare", TRIP)
    assert response.status_code == status
    assert error(response)["code"] == code


@WITH_TOMTOM
def test_provider_rate_limit_is_429_with_retry_after(
    client: Client, providers: respx.MockRouter
) -> None:
    for name in ("tomtom", "osrm"):
        providers[name].mock(return_value=httpx.Response(429, headers={"Retry-After": "40"}))
    response = post(client, "/api/plan/prepare", TRIP)
    assert response.status_code == 429
    assert response["Retry-After"] == "40"
    assert error(response)["details"] == {"retry_after_s": 40}


def test_forecast_out_of_range_is_422(client: Client, providers: respx.MockRouter) -> None:
    with patch("services.planning.prepare.weather_request", side_effect=_out_of_range):
        response = post(client, "/api/plan/prepare", TRIP)
    assert response.status_code == 422
    assert error(response)["code"] == "FORECAST_OUT_OF_RANGE"


def _out_of_range(*_: Any, **__: Any) -> Any:
    from services.infra.errors import ForecastOutOfRange

    raise ForecastOutOfRange("The trip ends beyond the 16-day forecast.")


def test_unexpected_failures_are_500_in_the_envelope(client: Client) -> None:
    with patch("api.views.plan.prepare_plan", side_effect=RuntimeError("boom")):
        response = post(client, "/api/plan/prepare", TRIP)
    assert response.status_code == 500
    assert error(response)["code"] == "INTERNAL_ERROR"
    assert "boom" not in response.content.decode()


@respx.mock
def test_place_suggestions(client: Client) -> None:
    respx.get("https://photon.komoot.io/api/").respond(
        json=fixture("photon/springfield_places.json")
    )
    response = client.get("/api/places/suggest", {"q": "Springfield"})
    assert response.status_code == 200
    assert response.json()[0] == {
        "label": "Springfield, IL",
        "lat": pytest.approx(39.8, abs=0.1),
        "lon": pytest.approx(-89.65, abs=0.1),
        "timezone": "America/Chicago",
    }


def test_suggestions_need_a_query(client: Client) -> None:
    response = client.get("/api/places/suggest")
    assert response.status_code == 400
    assert error(response)["code"] == "VALIDATION_ERROR"


@respx.mock
def test_throttled_clients_get_429_with_retry_after(
    client: Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    respx.get("https://photon.komoot.io/api/").respond(json={"features": []})
    monkeypatch.setattr(SuggestThrottle, "THROTTLE_RATES", {"suggest": "1/hour"})
    assert client.get("/api/places/suggest", {"q": "Denver"}).status_code == 200
    response = client.get("/api/places/suggest", {"q": "Denver"})
    assert response.status_code == 429
    assert error(response)["code"] == "RATE_LIMITED"
    assert int(response["Retry-After"]) > 0


@WITH_TOMTOM
def test_heatmap_over_http(client: Client, providers: respx.MockRouter) -> None:
    prepare_id = post(client, "/api/plan/prepare", TRIP).json()["prepare_id"]
    ready = post(client, "/api/heatmap/prepare", {"prepare_id": prepare_id})
    assert ready.status_code == 200
    request = ready.json()["weather_request"]
    weather = answers(
        WeatherRequest(request["url"], request["params"], tuple(map(tuple, request["points"])))
    )
    heatmap = post(client, "/api/heatmap/evaluate", {"prepare_id": prepare_id, "weather": weather})
    assert heatmap.status_code == 200
    body = heatmap.json()
    assert body["hours"] == 49
    assert len(body["levels"]) == 49 * len(body["points"])
