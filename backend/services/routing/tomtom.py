"""TomTom Routing API, truck mode."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from services.domain.types import LatLon
from services.infra.errors import NoRoute, UpstreamStatus
from services.infra.http import request_json
from services.routing.polyline import decode
from services.routing.protocol import Route, join_legs, time_profile

URL = "https://api.tomtom.com/routing/1/calculateRoute/{stops}/json"
KG_PER_LB = 0.45359237
# Without a cap TomTom times a loaded truck within 1 % of a car (ARCHITECTURE.md §3.3).
MAX_SPEED_KMH = 105  # ≈ 65 mph


@dataclass(frozen=True)
class TomTomRouter:
    api_key: str
    name: ClassVar[str] = "tomtom"

    def routes(
        self,
        stops: Sequence[LatLon],
        *,
        departure: datetime,
        gross_weight_lb: float,
        alternatives: int,
    ) -> list[Route]:
        path = ":".join(f"{lat:.6f},{lon:.6f}" for lat, lon in stops)
        params = {
            "key": self.api_key,
            "travelMode": "truck",
            "vehicleWeight": round(gross_weight_lb * KG_PER_LB),
            "vehicleMaxSpeed": MAX_SPEED_KMH,
            "maxAlternatives": alternatives,
            "departAt": departure.isoformat(timespec="seconds"),
            "traffic": "true",
            "routeRepresentation": "encodedPolyline",
            "instructionsType": "coded",
        }
        try:
            body = request_json(self.name, "GET", URL.format(stops=path), params=params)
        except UpstreamStatus as error:
            if _error_code(error.body) == "NO_ROUTE_FOUND":
                raise NoRoute("No truck route between these places.") from error
            raise
        return [parse_route(raw) for raw in body["routes"]]


def _error_code(body: Any) -> str | None:
    return body.get("detailedError", {}).get("code") if isinstance(body, dict) else None


def parse_route(raw: dict[str, Any]) -> Route:
    summary = raw["summary"]
    instructions = raw.get("guidance", {}).get("instructions", [])
    return Route(
        points=join_legs(
            decode(leg["encodedPolyline"], leg["encodedPolylinePrecision"]) for leg in raw["legs"]
        ),
        profile=time_profile(
            ((i["routeOffsetInMeters"], i["travelTimeInSeconds"]) for i in instructions),
            summary["lengthInMeters"],
            summary["travelTimeInSeconds"],
        ),
        provider=TomTomRouter.name,
    )
