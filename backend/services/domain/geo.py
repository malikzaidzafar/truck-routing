"""Distances, bearings and positions along a route, on a spherical Earth."""

import math
from bisect import bisect_right
from itertools import pairwise

from services.domain.types import LatLon

EARTH_RADIUS_MI = 3958.8


def distance_mi(a: LatLon, b: LatLon) -> float:
    """Great-circle (haversine) distance in miles."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(h))


def bearing_deg(a: LatLon, b: LatLon) -> float:
    """Initial compass bearing from a to b, 0–360 with 0 = north."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    y = math.sin(lon2 - lon1) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return math.degrees(math.atan2(y, x)) % 360


def destination(start: LatLon, bearing: float, miles: float) -> LatLon:
    """The point ``miles`` from ``start`` heading ``bearing`` degrees."""
    lat1, lon1 = map(math.radians, start)
    theta, delta = math.radians(bearing), miles / EARTH_RADIUS_MI
    lat2 = math.asin(
        math.sin(lat1) * math.cos(delta) + math.cos(lat1) * math.sin(delta) * math.cos(theta)
    )
    lon2 = lon1 + math.atan2(
        math.sin(theta) * math.sin(delta) * math.cos(lat1),
        math.cos(delta) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), (math.degrees(lon2) + 540) % 360 - 180


def cumulative_miles(points: list[LatLon]) -> list[float]:
    """Distance from the first point to each point along the line."""
    totals = [0.0]
    for a, b in pairwise(points):
        totals.append(totals[-1] + distance_mi(a, b))
    return totals


def _offset(p: LatLon, a: LatLon, b: LatLon) -> float:
    """Distance in degrees from p to segment a-b, treating degrees as flat (display only)."""
    dy, dx = b[0] - a[0], b[1] - a[1]
    if dx == dy == 0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dy + (p[1] - a[1]) * dx) / (dy * dy + dx * dx)))
    return math.hypot(p[0] - a[0] - t * dy, p[1] - a[1] - t * dx)


def simplify(points: list[LatLon], max_points: int) -> list[LatLon]:
    """Douglas–Peucker, loosening the tolerance until at most ``max_points`` remain."""
    if max_points < 2:
        raise ValueError("a line needs at least two points")
    tolerance = 1e-4  # degrees, about 11 m: invisible at any zoom that shows a whole route
    while True:
        keep = [False] * len(points)
        keep[0] = keep[-1] = True
        stack = [(0, len(points) - 1)]
        while stack:
            first, last = stack.pop()
            if last - first < 2:
                continue
            # The hot loop of every plan: a plain loop is ~3x faster than max() over a generator.
            a, b = points[first], points[last]
            index, worst = first, -1.0
            for i in range(first + 1, last):
                offset = _offset(points[i], a, b)
                if offset > worst:
                    index, worst = i, offset
            if worst > tolerance:
                keep[index] = True
                stack += [(first, index), (index, last)]
        kept = [p for p, k in zip(points, keep, strict=True) if k]
        if len(kept) <= max_points:
            return kept
        tolerance *= 2


def corridor_grid(
    lines: list[list[LatLon]], radius_mi: float, max_points: int, start_spacing_deg: float
) -> list[LatLon]:
    """Grid points within ``radius_mi`` of any line, coarsening the grid until at most
    ``max_points`` remain. Points sit on multiples of the spacing.

    ponytail: distance is measured to the lines' own vertices, so with sparse vertices a
    point slightly inside the corridor can be missed. Callers pass densified lines.
    """
    if max_points < 1:
        raise ValueError("a grid needs at least one point")
    vertices = [p for line in lines for p in line]
    if not vertices:
        return []
    cell = radius_mi / 69.0  # degrees of latitude; longitude cells are wider, which is safe
    buckets: dict[tuple[int, int], list[LatLon]] = {}
    for p in vertices:
        buckets.setdefault((math.floor(p[0] / cell), math.floor(p[1] / cell)), []).append(p)

    def inside(p: LatLon) -> bool:
        row, col = math.floor(p[0] / cell), math.floor(p[1] / cell)
        # Longitude degrees shrink towards the poles; widen the search to stay correct.
        reach = math.ceil(1 / max(math.cos(math.radians(p[0])), 0.01))
        return any(
            distance_mi(p, v) <= radius_mi
            for dr in (-1, 0, 1)
            for dc in range(-reach, reach + 1)
            for v in buckets.get((row + dr, col + dc), ())
        )

    lats, lons = [p[0] for p in vertices], [p[1] for p in vertices]
    # Start near the spacing that fits: corridor area / points, in square degrees.
    length = sum(distance_mi(a, b) for line in lines for a, b in pairwise(line))
    area_mi2 = length * 2 * radius_mi + math.pi * radius_mi**2
    shrink = max(math.cos(math.radians(sum(lats) / len(lats))), 0.01)
    estimate = math.sqrt(area_mi2 / (max_points * shrink)) / 69.0
    spacing = max(start_spacing_deg, 0.8 * estimate)
    while True:
        pad_lat = radius_mi / 69.0 + spacing
        pad_lon = pad_lat / max(math.cos(math.radians(max(map(abs, lats)))), 0.01)
        rows = range(
            math.floor((min(lats) - pad_lat) / spacing),
            math.ceil((max(lats) + pad_lat) / spacing) + 1,
        )
        cols = range(
            math.floor((min(lons) - pad_lon) / spacing),
            math.ceil((max(lons) + pad_lon) / spacing) + 1,
        )
        points = [
            (round(r * spacing, 4), round(c * spacing, 4))
            for r in rows
            for c in cols
            if inside((r * spacing, c * spacing))
        ]
        if len(points) <= max_points:
            return points
        spacing *= 1.25


def positions_at(points: list[LatLon], miles: list[float]) -> list[tuple[LatLon, float]]:
    """The point at each of ``miles`` along the line, with the road bearing there.

    Miles outside the line are clamped to its ends. Duplicate points are skipped.
    """
    cumulative = cumulative_miles(points)
    # Segment j runs from points[j] to points[j + 1]; only non-zero ones have a bearing.
    segments = [j for j in range(len(points) - 1) if cumulative[j + 1] > cumulative[j]]
    if not segments:
        raise ValueError("a route needs a non-zero length")
    starts = [cumulative[j] for j in segments]
    result = []
    for mile in miles:
        j = segments[max(bisect_right(starts, mile) - 1, 0)]
        a, b = points[j], points[j + 1]
        t = min(max((mile - cumulative[j]) / (cumulative[j + 1] - cumulative[j]), 0.0), 1.0)
        result.append(((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), bearing_deg(a, b)))
    return result
