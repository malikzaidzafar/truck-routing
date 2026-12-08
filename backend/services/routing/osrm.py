"""OSRM public demo server: the fallback when no TomTom key is configured.

OSRM routes cars, so every step's time is stretched to the truck's 65 mph cap.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import accumulate
from typing import Any, ClassVar

from services.domain.types import LatLon
from services.infra.errors import NoRoute, UpstreamStatus
from services.infra.http import request_json
from services.routing.polyline import decode
from services.routing.protocol import METERS_PER_MILE, Route, time_profile

URL = "https://router.project-osrm.org/route/v1/driving/{stops}"
TRUCK_MAX_MPH = 65
_MAX_M_PER_S = TRUCK_MAX_MPH * METERS_PER_MILE / 3600
_NO_ROUTE_CODES = {"NoRoute", "NoSegment"}


@dataclass(frozen=True)
class OsrmRouter:
    name: ClassVar[str] = "osrm"

    def routes(
        self,
        stops: Sequence[LatLon],
        *,
        departure: datetime,
        gross_weight_lb: float,
        alternatives: int,
    ) -> list[Route]:
        """``departure`` and weight are unused: the demo server has no traffic or trucks."""
        path = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in stops)
        params = {
            "alternatives": alternatives if alternatives else "false",
            "overview": "full",
            "geometries": "polyline6",
            "steps": "true",
        }
        try:
            body = request_json(self.name, "GET", URL.format(stops=path), params=params)
        except UpstreamStatus as error:
            if isinstance(error.body, dict) and error.body.get("code") in _NO_ROUTE_CODES:
                raise NoRoute("No truck route between these places.") from error
            raise
        if body.get("code") in _NO_ROUTE_CODES:
            raise NoRoute("No truck route between these places.")
        return [parse_route(raw) for raw in body["routes"]]


def parse_route(raw: dict[str, Any]) -> Route:
    steps = [step for leg in raw["legs"] for step in leg["steps"]]
    meters = list(accumulate(s["distance"] for s in steps))
    seconds = list(accumulate(max(s["duration"], s["distance"] / _MAX_M_PER_S) for s in steps))
    return Route(
        points=tuple(decode(raw["geometry"], 6)),
        profile=time_profile(zip(meters, seconds, strict=True), raw["distance"], seconds[-1]),
        provider=OsrmRouter.name,
    )
