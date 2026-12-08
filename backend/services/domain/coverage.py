"""Where checkpoints go, and how many route miles each one speaks for."""

import math
from collections import defaultdict
from itertools import pairwise

from services.domain.types import Level


def checkpoint_miles(length_mi: float, interval_mi: float) -> list[float]:
    """Origin, every ``interval_mi`` miles, and the destination.

    Brief: "Sample weather every 10 / 25 / 50 miles". Origin and destination are always
    checkpoints, so a trip shorter than the interval still gets two.
    """
    if interval_mi <= 0:
        raise ValueError("interval must be positive")
    if length_mi <= 0:
        return [0.0]
    steps = math.ceil(length_mi / interval_mi)
    return [min(k * interval_mi, length_mi) for k in range(steps)] + [length_mi]


def covered_miles(miles: list[float]) -> list[float]:
    """Each checkpoint covers half the gap before it and half the gap after it.

    The result adds up to the route length exactly.
    """
    if len(miles) < 2:
        return [0.0] * len(miles)
    edges = [miles[0], *((a + b) / 2 for a, b in pairwise(miles)), miles[-1]]
    return [b - a for a, b in pairwise(edges)]


def miles_by_level(levels: list[Level | None], covered: list[float]) -> dict[Level | None, float]:
    """Route miles at each level; ``None`` collects the unassessed miles."""
    totals: dict[Level | None, float] = defaultdict(float)
    for level, miles in zip(levels, covered, strict=True):
        totals[level] += miles
    return dict(totals)
