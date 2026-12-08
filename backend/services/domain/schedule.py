"""When the truck reaches each mile of a route.

Every ETA goes through ``Schedule``. ``ContinuousDriving`` assumes the truck never
stops; the hours-of-service schedule implements the same protocol.
"""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise
from typing import Protocol


@dataclass(frozen=True)
class TimeProfile:
    """Driving time along a route: mile ``miles[i]`` is reached after ``seconds[i]``.

    Between known points the truck moves at a steady speed.
    """

    miles: tuple[float, ...]
    seconds: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.miles) != len(self.seconds) or len(self.miles) < 2:
            raise ValueError("a time profile needs at least two matching points")
        if self.miles[0] != 0 or self.seconds[0] != 0:
            raise ValueError("a time profile starts at mile 0, second 0")
        for values in (self.miles, self.seconds):
            if any(b < a for a, b in pairwise(values)):
                raise ValueError("a time profile never goes backwards")
        if self.miles[-1] <= 0:
            raise ValueError("a time profile needs a non-zero length")

    @classmethod
    def proportional(cls, length_mi: float, total_seconds: float) -> "TimeProfile":
        """Fallback when the router gives only a total: constant speed end to end."""
        return cls((0.0, length_mi), (0.0, total_seconds))

    @property
    def length_mi(self) -> float:
        return self.miles[-1]

    @property
    def total_seconds(self) -> float:
        return self.seconds[-1]

    def seconds_at(self, mile: float) -> float:
        """Driving seconds to reach ``mile``, clamped to the route's ends."""
        mile = min(max(mile, 0.0), self.length_mi)
        i = min(bisect_right(self.miles, mile), len(self.miles) - 1)
        m0, m1 = self.miles[i - 1], self.miles[i]
        s0, s1 = self.seconds[i - 1], self.seconds[i]
        return s1 if m1 == m0 else s0 + (s1 - s0) * (mile - m0) / (m1 - m0)

    def mile_at(self, seconds: float) -> float:
        """The mile reached after ``seconds`` of driving, clamped to the route's ends."""
        seconds = min(max(seconds, 0.0), self.total_seconds)
        i = max(bisect_left(self.seconds, seconds), 1)
        m0, m1 = self.miles[i - 1], self.miles[i]
        s0, s1 = self.seconds[i - 1], self.seconds[i]
        return m0 if s1 == s0 else m0 + (m1 - m0) * (seconds - s0) / (s1 - s0)


class Schedule(Protocol):
    def wallclock_at(self, mile: float) -> datetime: ...

    @property
    def total_seconds(self) -> float: ...


@dataclass(frozen=True)
class ContinuousDriving:
    """No stops: what a plain route planner assumes."""

    departure: datetime
    profile: TimeProfile

    def wallclock_at(self, mile: float) -> datetime:
        return self.departure + timedelta(seconds=self.profile.seconds_at(mile))

    @property
    def total_seconds(self) -> float:
        return self.profile.total_seconds
