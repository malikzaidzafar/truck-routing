"""When the truck reaches each mile once it makes the stops the law requires.

``HosSchedule`` simulates the FMCSA property-carrying rules (ARCHITECTURE.md §5.4) and
implements the same ``Schedule`` protocol as ``ContinuousDriving``.
"""

from bisect import bisect_left
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from functools import cached_property

from services.domain import hos_rules as R
from services.domain.schedule import TimeProfile

# Float slack when deciding which limit a drive ran into: far below a second.
EPSILON_S = 1e-6


class Activity(StrEnum):
    DRIVE = "drive"
    BREAK_30 = "break_30"
    FUEL = "fuel"
    REST_10 = "rest_10"
    RESTART_34 = "restart_34"


@dataclass(frozen=True)
class Event:
    activity: Activity
    start: datetime
    end: datetime
    start_mile: float
    end_mile: float


@dataclass(frozen=True)
class DriverState:
    """The driver's clocks at departure. The default is a fresh driver.

    No break is assumed since the driver started driving, so the 30-minute break
    falls due after ``8 h - driven_s`` more driving.
    """

    driven_s: float = 0.0  # driving since the last 10-hour rest
    on_duty_s: float = 0.0  # time since the 14-hour window opened
    cycle_s: float = 0.0  # on-duty time in the current 70-hour cycle

    def __post_init__(self) -> None:
        if min(self.driven_s, self.on_duty_s, self.cycle_s) < 0:
            raise ValueError("driver hours are never negative")

    def after_waiting(self, seconds: float) -> "DriverState":
        """The clocks after ``seconds`` off duty before leaving. Ten hours or more is a full
        rest; less leaves the driving time alone while an open 14-hour window runs on."""
        if seconds >= R.REST_S:
            return DriverState(cycle_s=self.cycle_s)
        if self.on_duty_s == 0:
            return self
        return replace(self, on_duty_s=self.on_duty_s + seconds)


@dataclass(frozen=True)
class RestChange:
    """How one 10-hour rest departs from "drive to the limit, then rest"."""

    earlier_s: float = 0.0
    extra_s: float = 0.0

    def __post_init__(self) -> None:
        if not 0 <= self.earlier_s <= R.REST_EARLIEST_S or self.extra_s < 0:
            raise ValueError("a rest moves at most 6 hours earlier and is never shortened")


FRESH = DriverState()
BASELINE = RestChange()


@dataclass(frozen=True)
class HosSchedule:
    """``rests[i]`` changes the i-th 10-hour rest; rests beyond it follow the baseline."""

    departure: datetime
    profile: TimeProfile
    driver: DriverState = FRESH
    rests: tuple[RestChange, ...] = ()

    @cached_property
    def events(self) -> tuple[Event, ...]:
        return tuple(_simulate(self))

    @cached_property
    def _drives(self) -> tuple[list[Event], list[float]]:
        drives = [e for e in self.events if e.activity is Activity.DRIVE]
        return drives, [e.end_mile for e in drives]

    def wallclock_at(self, mile: float) -> datetime:
        """When the truck reaches ``mile``; at a stop, when it arrives there."""
        drives, ends = self._drives
        if not drives:
            return self.departure
        drive = drives[min(bisect_left(ends, mile), len(drives) - 1)]
        offset = self.profile.seconds_at(mile) - self.profile.seconds_at(drive.start_mile)
        length = (drive.end - drive.start).total_seconds()
        return drive.start + timedelta(seconds=min(max(offset, 0.0), length))

    @property
    def total_seconds(self) -> float:
        end = self.events[-1].end if self.events else self.departure
        return (end - self.departure).total_seconds()


def _simulate(schedule: HosSchedule) -> list[Event]:
    """Drive until the nearest limit, take the stop it calls for, repeat.

    ponytail: hours never roll off the 8-day cycle during the trip, so a long trip can
    restart slightly earlier than a recap would allow; it never plans an illegal hour.
    """
    profile, driver = schedule.profile, schedule.driver
    events: list[Event] = []
    clock, done = schedule.departure, 0.0
    driven, on_duty, since_break, cycle = (
        driver.driven_s,
        driver.on_duty_s,
        driver.driven_s,
        driver.cycle_s,
    )
    fuel_mile, rest_index = R.FUEL_EVERY_MI, 0

    def stop(activity: Activity, seconds: float) -> None:
        nonlocal clock
        mile = profile.mile_at(done)
        events.append(Event(activity, clock, clock + timedelta(seconds=seconds), mile, mile))
        clock += timedelta(seconds=seconds)

    while True:
        change = schedule.rests[rest_index] if rest_index < len(schedule.rests) else BASELINE
        to_rest = max(
            min(R.DRIVING_LIMIT_S - driven, R.WINDOW_LIMIT_S - on_duty) - change.earlier_s, 0.0
        )
        to_break = max(R.BREAK_AFTER_S - since_break, 0.0)
        to_cycle = max(R.CYCLE_LIMIT_S - cycle, 0.0)
        fuel_due = fuel_mile < profile.length_mi - R.FUEL_SKIP_NEAR_END_MI
        to_fuel = profile.seconds_at(fuel_mile) - done if fuel_due else float("inf")
        to_end = profile.total_seconds - done
        step = min(to_rest, to_break, to_cycle, to_fuel, to_end)
        if step > 0:
            start_mile = profile.mile_at(done)
            done += step
            end = clock + timedelta(seconds=step)
            events.append(Event(Activity.DRIVE, clock, end, start_mile, profile.mile_at(done)))
            clock = end
            driven, on_duty, since_break, cycle = (
                driven + step,
                on_duty + step,
                since_break + step,
                cycle + step,
            )
        if to_end - step <= EPSILON_S:
            return events
        if to_cycle - step <= EPSILON_S:
            stop(Activity.RESTART_34, R.RESTART_S)
            driven = on_duty = since_break = cycle = 0.0
        elif to_rest - step <= EPSILON_S:
            stop(Activity.REST_10, R.REST_S + change.extra_s)
            driven = on_duty = since_break = 0.0
            rest_index += 1
        elif to_fuel - step <= EPSILON_S:
            # Fuelling is on-duty time that isn't driving, so it also counts as the break.
            stop(Activity.FUEL, R.FUEL_S)
            on_duty, since_break, cycle = on_duty + R.FUEL_S, 0.0, cycle + R.FUEL_S
            fuel_mile += R.FUEL_EVERY_MI
        else:
            stop(Activity.BREAK_30, R.BREAK_S)
            on_duty, since_break = on_duty + R.BREAK_S, 0.0
