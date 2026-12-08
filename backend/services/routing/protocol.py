"""What every router returns, independent of the provider."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Protocol

from services.domain.schedule import TimeProfile
from services.domain.types import LatLon

METERS_PER_MILE = 1609.344


@dataclass(frozen=True)
class Route:
    points: tuple[LatLon, ...]
    profile: TimeProfile
    provider: str

    @property
    def length_mi(self) -> float:
        return self.profile.length_mi

    @property
    def total_seconds(self) -> float:
        return self.profile.total_seconds


class Router(Protocol):
    name: ClassVar[str]

    def routes(
        self,
        stops: Sequence[LatLon],
        *,
        departure: datetime,
        gross_weight_lb: float,
        alternatives: int,
    ) -> list[Route]:
        """Routes through ``stops`` (origin, optional via points, destination), best first."""
        ...


def time_profile(
    offsets: Iterable[tuple[float, float]], length_m: float, total_s: float
) -> TimeProfile:
    """A profile from (meters along route, seconds) pairs, pinned to the route's totals.

    Pairs that would run backwards are lifted to keep the profile monotonic.
    """
    miles, seconds = [0.0], [0.0]
    for meters, secs in offsets:
        if 0 < meters < length_m:
            miles.append(max(meters / METERS_PER_MILE, miles[-1]))
            seconds.append(min(max(secs, seconds[-1]), total_s))
    miles.append(length_m / METERS_PER_MILE)
    seconds.append(max(total_s, seconds[-1]))
    return TimeProfile(tuple(miles), tuple(seconds))


def join_legs(legs: Iterable[list[LatLon]]) -> tuple[LatLon, ...]:
    """Concatenate leg geometries, dropping the point each leg repeats from the last."""
    points: list[LatLon] = []
    for leg in legs:
        points += leg[1:] if points and leg and leg[0] == points[-1] else leg
    return tuple(points)
