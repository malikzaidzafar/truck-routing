"""Move and lengthen the 10-hour rests so the truck waits out the weather (ARCHITECTURE.md §5.5).

Greedy, rest by rest: each rest tries every start up to 6 h earlier (30 min steps) and
every extension, with later rests following the baseline policy. A change is kept only if
it is strictly better by ``Verdict.key``: safer by the ranking key, then not parked in
High or worse weather, then faster.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace

from services.domain import hos_rules as R
from services.domain.hos import BASELINE, Activity, HosSchedule, RestChange
from services.domain.ranking import RouteSummary

# Unknown miles may only grow by float noise.
UNKNOWN_SLACK_MI = 1e-6


@dataclass(frozen=True)
class Verdict:
    """How a route fares under one schedule."""

    summary: RouteSummary
    parked_badly: bool = False  # a rest falls on High or worse weather

    def key(self) -> tuple[float, ...]:
        *safety, seconds = self.summary.key()
        return (*safety, self.parked_badly, seconds)


Assess = Callable[[HosSchedule], Verdict]

EARLIER_S = tuple(
    i * R.REST_EARLIER_STEP_S for i in range(int(R.REST_EARLIEST_S / R.REST_EARLIER_STEP_S) + 1)
)
CHOICES = tuple(RestChange(e, x) for e in EARLIER_S for x in R.REST_EXTRA_S if e or x)


def rest_count(schedule: HosSchedule) -> int:
    return sum(e.activity is Activity.REST_10 for e in schedule.events)


def _with(schedule: HosSchedule, index: int, change: RestChange) -> HosSchedule:
    rests = schedule.rests[:index] + (BASELINE,) * (index - len(schedule.rests))
    return replace(schedule, rests=(*rests, change))


def plan_rests(baseline: HosSchedule, assess: Assess) -> tuple[HosSchedule, Verdict]:
    """The best schedule found and its verdict; ``baseline`` itself if nothing beats it.

    A change never trades known weather for Unknown: pushing a checkpoint past the end of
    the forecast must not count as avoiding the storm.
    """
    best, verdict = baseline, assess(baseline)
    unknown_cap = verdict.summary.miles(None) + UNKNOWN_SLACK_MI
    index = 0
    while index < rest_count(best):
        start = best
        for change in CHOICES:
            candidate = _with(start, index, change)
            trial = assess(candidate)
            if trial.summary.miles(None) <= unknown_cap and trial.key() < verdict.key():
                best, verdict = candidate, trial
        index += 1
    return best, verdict
