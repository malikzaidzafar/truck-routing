"""Rank routes and explain the recommendation.

Brief: "Prefer: 1. Fewest Severe miles 2. Fewest High miles 3. Lowest average risk
4. Shortest travel times". Before that, routes fall into groups: assessed first, then
insufficient data, then blocked (any No Travel). Only an assessed route is recommended.
"""

import math
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from services.domain.rules import (
    AVERAGE_RISK_DECIMALS,
    INSUFFICIENT_DATA_SHARE,
    RISK_MILES_DECIMALS,
)
from services.domain.types import Level


class Group(IntEnum):
    ASSESSED = 0
    INSUFFICIENT_DATA = 1
    BLOCKED = 2


class Criterion(StrEnum):
    BLOCKED = "blocked"
    INSUFFICIENT_DATA = "insufficient_data"
    SEVERE_MILES = "severe_miles"
    HIGH_MILES = "high_miles"
    AVERAGE_RISK = "average_risk"
    TRAVEL_TIME = "travel_time"
    TIE = "tie"


class Outcome(StrEnum):
    RECOMMENDED = "recommended"
    ALL_BLOCKED = "all_blocked"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True)
class RouteSummary:
    """A route's miles at each level (``None`` = unassessed) and its total trip time."""

    route_id: str
    miles_by_level: dict[Level | None, float]
    total_seconds: float

    def __post_init__(self) -> None:
        if self.length_mi <= 0:
            raise ValueError("a route needs a non-zero length")

    def miles(self, level: Level | None) -> float:
        return self.miles_by_level.get(level, 0.0)

    @property
    def length_mi(self) -> float:
        return sum(self.miles_by_level.values())

    @property
    def unassessed_share(self) -> float:
        return self.miles(None) / self.length_mi

    @property
    def average_risk(self) -> float | None:
        """Distance-weighted over assessed miles, Low 0 to No Travel 4."""
        assessed = self.length_mi - self.miles(None)
        if assessed <= 0:
            return None
        weighted = sum(lvl * mi for lvl, mi in self.miles_by_level.items() if lvl is not None)
        return weighted / assessed

    @property
    def group(self) -> Group:
        if self.miles(Level.NO_TRAVEL) > 0:
            return Group.BLOCKED
        if self.unassessed_share > INSUFFICIENT_DATA_SHARE:
            return Group.INSUFFICIENT_DATA
        return Group.ASSESSED

    def key(self) -> tuple[float, ...]:
        average = self.average_risk
        return (
            self.group,
            round(self.miles(Level.SEVERE), RISK_MILES_DECIMALS),
            round(self.miles(Level.HIGH), RISK_MILES_DECIMALS),
            math.inf if average is None else round(average, AVERAGE_RISK_DECIMALS),
            self.total_seconds,
        )


@dataclass(frozen=True)
class Comparison:
    """Why the leader ranks above ``route_id``: the first criterion that separated them."""

    route_id: str
    criterion: Criterion
    leader_value: float | None  # None: average risk of a route with no assessed miles
    other_value: float | None


@dataclass(frozen=True)
class Ranking:
    order: tuple[str, ...]
    outcome: Outcome
    recommended: str | None
    why: tuple[Comparison, ...]


_KEY_CRITERIA = (
    Criterion.SEVERE_MILES,
    Criterion.HIGH_MILES,
    Criterion.AVERAGE_RISK,
    Criterion.TRAVEL_TIME,
)


def _value(route: RouteSummary, criterion: Criterion) -> float | None:
    match criterion:
        case Criterion.BLOCKED:
            return route.miles(Level.NO_TRAVEL)
        case Criterion.INSUFFICIENT_DATA:
            return route.unassessed_share
        case Criterion.SEVERE_MILES:
            return route.miles(Level.SEVERE)
        case Criterion.HIGH_MILES:
            return route.miles(Level.HIGH)
        case Criterion.AVERAGE_RISK:
            return route.average_risk
        case _:
            return route.total_seconds


def _compare(leader: RouteSummary, other: RouteSummary) -> Comparison:
    if leader.group != other.group:
        criterion = (
            Criterion.BLOCKED if other.group is Group.BLOCKED else Criterion.INSUFFICIENT_DATA
        )
    else:
        decided = (
            c
            for c, a, b in zip(_KEY_CRITERIA, leader.key()[1:], other.key()[1:], strict=True)
            if a != b
        )
        criterion = next(decided, Criterion.TIE)
    return Comparison(
        other.route_id, criterion, _value(leader, criterion), _value(other, criterion)
    )


def rank(routes: list[RouteSummary]) -> Ranking:
    """Order routes best first; ties keep the input order."""
    if not routes:
        raise ValueError("nothing to rank")
    ordered = sorted(routes, key=RouteSummary.key)
    leader = ordered[0]
    outcome = {
        Group.ASSESSED: Outcome.RECOMMENDED,
        Group.INSUFFICIENT_DATA: Outcome.INSUFFICIENT_DATA,
        Group.BLOCKED: Outcome.ALL_BLOCKED,
    }[leader.group]
    return Ranking(
        order=tuple(r.route_id for r in ordered),
        outcome=outcome,
        recommended=leader.route_id if outcome is Outcome.RECOMMENDED else None,
        why=tuple(_compare(leader, other) for other in ordered[1:]),
    )
