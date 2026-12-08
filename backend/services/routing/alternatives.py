"""Turn a router's answers into up to three distinct, sensible truck routes."""

import math
from collections import defaultdict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache

from services.domain.geo import destination, distance_mi, positions_at
from services.domain.types import LatLon
from services.infra.errors import ServiceError
from services.routing.protocol import Route, Router

WANTED = 3
# Measured on TomTom, Chicago to Denver: 5 alternatives take ~15 s, 2 take ~4.6 s. Two are
# enough for three routes; detours cover the case where they turn out to be duplicates.
MAX_ALTERNATIVES = WANTED - 1
# A route is a near-duplicate when ≥ 90 % of the shorter one's 1 mi samples lie within
# 500 m of the other.
DUPLICATE_SHARE = 0.9
DUPLICATE_RADIUS_MI = 500 / 1609.344
SAMPLE_MI = 1.0
# ponytail: the other route is densified every 0.1 mi rather than measured segment by
# segment, so "within 500 m" is accurate to about ±80 m. Fine for spotting duplicates.
DENSIFY_MI = 0.1
CELL_DEG = 0.01  # ≥ 500 m at US latitudes, so a 3x3 cell neighbourhood is enough
# Absurd detours are dropped: at most 1.6x the fastest route's length.
DETOUR_CAP = 1.6
# Via points sideways of the fastest route's midpoint, as a share of its length.
DETOUR_OFFSETS = (0.10, -0.10, 0.20, -0.20)


# Sampling a route is the expensive part, and select() compares each route several times.
# Routes are immutable, so a small bounded cache is safe across requests.
@lru_cache(maxsize=32)
def _samples(route: Route, step_mi: float) -> tuple[LatLon, ...]:
    count = max(1, math.floor(route.length_mi / step_mi))
    miles = [k * step_mi for k in range(count + 1)]
    return tuple(point for point, _ in positions_at(list(route.points), miles))


def _cell(point: LatLon) -> tuple[int, int]:
    return math.floor(point[0] / CELL_DEG), math.floor(point[1] / CELL_DEG)


@lru_cache(maxsize=16)
def _grid(route: Route) -> dict[tuple[int, int], list[LatLon]]:
    grid: dict[tuple[int, int], list[LatLon]] = defaultdict(list)
    for point in _samples(route, DENSIFY_MI):
        grid[_cell(point)].append(point)
    return grid


def is_near_duplicate(a: Route, b: Route) -> bool:
    shorter, longer = sorted((a, b), key=lambda r: r.length_mi)
    grid = _grid(longer)

    def near(point: LatLon) -> bool:
        row, col = _cell(point)
        return any(
            distance_mi(point, other) <= DUPLICATE_RADIUS_MI
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
            for other in grid.get((row + dr, col + dc), ())
        )

    samples = _samples(shorter, SAMPLE_MI)
    return sum(map(near, samples)) >= DUPLICATE_SHARE * len(samples)


def select(candidates: Sequence[Route]) -> list[Route]:
    """Fastest first, within the detour cap, with near-duplicates removed."""
    if not candidates:
        return []
    fastest = min(candidates, key=lambda r: r.total_seconds)
    capped = [r for r in candidates if r.length_mi <= DETOUR_CAP * fastest.length_mi]
    chosen: list[Route] = []
    for route in sorted(capped, key=lambda r: r.total_seconds):
        if not any(is_near_duplicate(route, kept) for kept in chosen):
            chosen.append(route)
    return chosen


def detour_vias(route: Route) -> list[LatLon]:
    """Via points perpendicular to the route at its midpoint."""
    [(middle, bearing)] = positions_at(list(route.points), [route.length_mi / 2])
    return [
        destination(middle, bearing + math.copysign(90, share), abs(share) * route.length_mi)
        for share in DETOUR_OFFSETS
    ]


def choose_routes(
    router: Router,
    origin: LatLon,
    destination_: LatLon,
    *,
    departure: datetime,
    gross_weight_lb: float,
) -> list[Route]:
    """Up to three distinct routes; detours are tried when the router offers fewer."""
    candidates = router.routes(
        [origin, destination_],
        departure=departure,
        gross_weight_lb=gross_weight_lb,
        alternatives=MAX_ALTERNATIVES,
    )
    chosen = select(candidates)
    if len(chosen) < WANTED and chosen:

        def via(point: LatLon) -> list[Route]:
            try:
                return router.routes(
                    [origin, point, destination_],
                    departure=departure,
                    gross_weight_lb=gross_weight_lb,
                    alternatives=0,
                )
            except ServiceError:
                return []  # a via point in a lake or a failed call just means one fewer option

        vias = detour_vias(chosen[0])
        with ThreadPoolExecutor(max_workers=len(vias)) as pool:
            detours = [r for found in pool.map(via, vias) for r in found]
        chosen = select([*candidates, *detours])
    return chosen[:WANTED]
