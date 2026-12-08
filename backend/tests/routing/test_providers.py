"""TomTom and OSRM adapters against recorded real responses."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from services.domain.geo import distance_mi
from services.infra.errors import NoRoute, UpstreamStatus
from services.routing import osrm, tomtom
from services.routing.osrm import OsrmRouter
from services.routing.polyline import decode
from services.routing.protocol import METERS_PER_MILE
from services.routing.tomtom import TomTomRouter

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
CHICAGO, DENVER, KANSAS_CITY = (41.8781, -87.6298), (39.7392, -104.9903), (39.0997, -94.5786)
DEPARTURE = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


def test_decodes_the_reference_polyline() -> None:
    points = decode("_p~iF~ps|U_ulLnnqC_mqNvxq`@", 5)
    assert points == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]


def test_tomtom_routes_run_chicago_to_denver_with_a_time_profile() -> None:
    raw = fixture("tomtom/chicago_denver.json")["routes"]
    routes = [tomtom.parse_route(r) for r in raw]
    assert len(routes) == 6
    for route, r in zip(routes, raw, strict=True):
        assert distance_mi(route.points[0], CHICAGO) < 2
        assert distance_mi(route.points[-1], DENVER) < 2
        assert route.length_mi == pytest.approx(r["summary"]["lengthInMeters"] / METERS_PER_MILE)
        assert route.total_seconds == r["summary"]["travelTimeInSeconds"]
        assert len(route.profile.miles) > 30  # guidance points, not a straight line


def test_tomtom_via_route_joins_its_legs() -> None:
    route = tomtom.parse_route(fixture("tomtom/chicago_via_kansas_city.json")["routes"][0])
    assert len(route.points) == len(set(route.points)) or route.points[0] != route.points[1]
    assert min(distance_mi(p, KANSAS_CITY) for p in route.points) < 5
    assert route.length_mi == pytest.approx(1_844_280 / METERS_PER_MILE)


def test_tomtom_without_guidance_falls_back_to_constant_speed() -> None:
    raw = fixture("tomtom/chicago_denver.json")["routes"][0]
    route = tomtom.parse_route({**raw, "guidance": {}})
    assert route.profile.miles == (0.0, route.length_mi)


@respx.mock
def test_tomtom_request_asks_for_a_capped_heavy_truck() -> None:
    call = respx.get(url__startswith="https://api.tomtom.com/").respond(
        json=fixture("tomtom/chicago_denver.json")
    )
    routes = TomTomRouter("k").routes(
        [CHICAGO, DENVER], departure=DEPARTURE, gross_weight_lb=60_000, alternatives=5
    )
    params = call.calls.last.request.url.params
    assert params["travelMode"] == "truck"
    assert params["vehicleWeight"] == "27216"
    assert params["vehicleMaxSpeed"] == "105"
    assert params["departAt"] == "2026-12-08T14:00:00+00:00"
    assert len(routes) == 6


@respx.mock
def test_tomtom_no_route_found_is_no_route() -> None:
    respx.get(url__startswith="https://api.tomtom.com/").respond(
        400, json=fixture("tomtom/no_route.json")
    )
    with pytest.raises(NoRoute):
        TomTomRouter("k").routes(
            [(21.3069, -157.8583), DENVER], departure=DEPARTURE, gross_weight_lb=0, alternatives=0
        )


@respx.mock
def test_tomtom_other_client_errors_pass_through() -> None:
    respx.get(url__startswith="https://api.tomtom.com/").respond(403, text="bad key")
    with pytest.raises(UpstreamStatus):
        TomTomRouter("k").routes(
            [CHICAGO, DENVER], departure=DEPARTURE, gross_weight_lb=0, alternatives=0
        )


def test_osrm_times_are_stretched_to_the_truck_speed_cap() -> None:
    raw = fixture("osrm/chicago_denver.json")["routes"]
    routes = [osrm.parse_route(r) for r in raw]
    assert len(routes) == 2  # OSRM offers only two here; detours make up the third
    for route in routes:
        assert distance_mi(route.points[0], CHICAGO) < 2
        assert route.total_seconds >= route.length_mi / 65 * 3600


@respx.mock
def test_osrm_request_uses_lon_lat_order() -> None:
    call = respx.get(url__startswith="https://router.project-osrm.org/").respond(
        json=fixture("osrm/chicago_denver.json")
    )
    OsrmRouter().routes([CHICAGO, DENVER], departure=DEPARTURE, gross_weight_lb=0, alternatives=0)
    assert "-87.629800,41.878100;-104.990300,39.739200" in str(call.calls.last.request.url)
    assert call.calls.last.request.url.params["alternatives"] == "false"


@respx.mock
@pytest.mark.parametrize(
    "response",
    [httpx.Response(400, json={"code": "NoRoute"}), httpx.Response(200, json={"code": "NoRoute"})],
    ids=["as_400", "as_200"],
)
def test_osrm_no_route_is_no_route(response: httpx.Response) -> None:
    respx.get(url__startswith="https://router.project-osrm.org/").mock(return_value=response)
    with pytest.raises(NoRoute):
        OsrmRouter().routes(
            [CHICAGO, DENVER], departure=DEPARTURE, gross_weight_lb=0, alternatives=1
        )


@respx.mock
def test_osrm_other_client_errors_pass_through() -> None:
    respx.get(url__startswith="https://router.project-osrm.org/").respond(400, text="bad")
    with pytest.raises(UpstreamStatus):
        OsrmRouter().routes(
            [CHICAGO, DENVER], departure=DEPARTURE, gross_weight_lb=0, alternatives=1
        )
