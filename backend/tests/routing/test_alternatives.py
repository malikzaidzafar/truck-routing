import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar

import pytest

from services.domain.geo import distance_mi, positions_at
from services.domain.types import LatLon
from services.infra.errors import UpstreamError
from services.routing import osrm, tomtom
from services.routing.alternatives import (
    choose_routes,
    detour_vias,
    is_near_duplicate,
    select,
)
from services.routing.protocol import Route

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
TOMTOM = [
    tomtom.parse_route(r)
    for r in json.loads((FIXTURES / "tomtom/chicago_denver.json").read_text())["routes"]
]
OSRM = [
    osrm.parse_route(r)
    for r in json.loads((FIXTURES / "osrm/chicago_denver.json").read_text())["routes"]
]
VIA_KC = tomtom.parse_route(
    json.loads((FIXTURES / "tomtom/chicago_via_kansas_city.json").read_text())["routes"][0]
)
CHICAGO, DENVER = (41.8781, -87.6298), (39.7392, -104.9903)


def test_a_route_duplicates_itself() -> None:
    assert is_near_duplicate(TOMTOM[0], TOMTOM[0])


def test_the_same_road_from_two_providers_is_a_duplicate() -> None:
    assert is_near_duplicate(TOMTOM[0], OSRM[0])


def test_a_route_through_kansas_city_is_distinct() -> None:
    assert not is_near_duplicate(TOMTOM[0], VIA_KC)


def test_select_keeps_fastest_first_and_drops_duplicates() -> None:
    chosen = select([TOMTOM[0], OSRM[0], VIA_KC])
    assert chosen[0] is TOMTOM[0]
    assert OSRM[0] not in chosen
    assert VIA_KC in chosen


def test_select_drops_detours_beyond_the_cap() -> None:
    fastest = TOMTOM[0]
    stretched = Route(VIA_KC.points, VIA_KC.profile.proportional(fastest.length_mi * 1.7, 1e9), "x")
    assert stretched not in select([fastest, stretched])


def test_select_of_nothing_is_nothing() -> None:
    assert select([]) == []


def test_tomtom_offers_at_least_three_distinct_chicago_denver_routes() -> None:
    assert len(select(TOMTOM)) >= 3


def test_detour_vias_sit_sideways_of_the_midpoint() -> None:
    route = TOMTOM[0]
    [(middle, _)] = positions_at(list(route.points), [route.length_mi / 2])
    vias = detour_vias(route)
    assert [round(distance_mi(middle, v) / route.length_mi, 2) for v in vias] == [
        0.1,
        0.1,
        0.2,
        0.2,
    ]
    assert distance_mi(vias[0], vias[1]) == pytest.approx(0.2 * route.length_mi, rel=0.01)


class FakeRouter:
    """Answers the direct request with OSRM's two routes and detours with the KC route."""

    name: ClassVar[str] = "fake"

    def __init__(self) -> None:
        self.via_calls: list[Sequence[LatLon]] = []

    def routes(
        self,
        stops: Sequence[LatLon],
        *,
        departure: datetime,
        gross_weight_lb: float,
        alternatives: int,
    ) -> list[Route]:
        if len(stops) == 2:
            return OSRM
        self.via_calls.append(stops)
        if len(self.via_calls) == 1:
            raise UpstreamError("via failed")
        return [VIA_KC]


def test_detours_fill_in_when_the_router_offers_too_few() -> None:
    router = FakeRouter()
    chosen = choose_routes(
        router, CHICAGO, DENVER, departure=datetime(2026, 12, 8, tzinfo=UTC), gross_weight_lb=0
    )
    assert len(router.via_calls) == 4  # one failed; the others all found the KC route
    assert chosen[0] is OSRM[0]
    assert set(chosen) == {*OSRM, VIA_KC}


def test_no_detours_when_the_router_offers_enough() -> None:
    class Generous(FakeRouter):
        def routes(self, stops: Sequence[LatLon], **_: object) -> list[Route]:  # type: ignore[override]
            self.via_calls.append(stops)
            return TOMTOM

    router = Generous()
    chosen = choose_routes(
        router, CHICAGO, DENVER, departure=datetime(2026, 12, 8, tzinfo=UTC), gross_weight_lb=0
    )
    assert len(router.via_calls) == 1
    assert len(chosen) == 3
