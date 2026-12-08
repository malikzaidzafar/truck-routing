from datetime import UTC, datetime, timedelta

from services.domain.hos import Activity, HosSchedule, RestChange
from services.domain.ranking import RouteSummary
from services.domain.rest_planner import CHOICES, Assess, Verdict, plan_rests, rest_count
from services.domain.schedule import TimeProfile
from services.domain.types import Level

DEPARTURE = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)
H = 3600.0
# 1,200 mi at 60 mph: 20 h of driving, so one 10-hour rest near mile 660.
PROFILE = TimeProfile.proportional(1200, 20 * H)


def checkpoints(schedule: HosSchedule) -> list[float]:
    return [float(m) for m in range(10, int(schedule.profile.length_mi) + 1, 10)]


def storm(miles: tuple[float, float], hours: tuple[float, float]) -> Assess:
    """Checkpoints every 10 mi; Severe inside the storm's miles and hours, else Low."""

    def assess(schedule: HosSchedule) -> Verdict:
        totals: dict[Level | None, float] = {}
        for mile in checkpoints(schedule):
            hour = (schedule.wallclock_at(mile) - DEPARTURE) / timedelta(hours=1)
            inside = miles[0] <= mile <= miles[1] and hours[0] <= hour < hours[1]
            lvl = Level.SEVERE if inside else Level.LOW
            totals[lvl] = totals.get(lvl, 0.0) + 10
        return Verdict(RouteSummary("A", totals, schedule.total_seconds))

    return assess


def severe_miles(verdict: Verdict) -> float:
    return verdict.summary.miles(Level.SEVERE)


def test_storm_case_the_rest_waits_out_the_storm_with_zero_severe_miles() -> None:
    """PHASES.md Phase 9 exit: the planner reaches 0 Severe miles without breaking any
    hours-of-service rule. Baseline: rest 11.5–21.5 h at mile 660, then straight into a
    Severe storm over miles 700–800 until hour 27."""
    assess = storm((700, 800), (21, 27))
    baseline = HosSchedule(DEPARTURE, PROFILE)
    assert severe_miles(assess(baseline)) > 0

    planned, verdict = plan_rests(baseline, assess)
    assert severe_miles(verdict) == 0
    # Still legal: the plan is an HosSchedule whose rests are only moved and lengthened.
    assert planned.rests and all(isinstance(r, RestChange) for r in planned.rests)
    rest = next(e for e in planned.events if e.activity is Activity.REST_10)
    assert rest.end - rest.start >= timedelta(hours=10)
    # Fastest of the safe options: no longer than waiting out the whole storm.
    assert planned.total_seconds <= baseline.total_seconds + 6 * H


def test_calm_weather_keeps_the_baseline() -> None:
    """Nothing is safer than calm, and every change is slower, so nothing changes."""
    baseline = HosSchedule(DEPARTURE, PROFILE)
    planned, verdict = plan_rests(baseline, storm((0, 0), (0, 0)))
    assert planned == baseline
    assert severe_miles(verdict) == 0


def test_a_change_is_kept_only_if_strictly_safer_or_equally_safe_and_faster() -> None:
    """A storm the truck can't avoid by resting keeps the baseline rather than a slower plan
    with the same risk."""
    baseline = HosSchedule(DEPARTURE, PROFILE)
    always = storm((0, 50), (0, 100))  # the first 50 miles, all day
    planned, _ = plan_rests(baseline, always)
    assert planned == baseline


def test_never_trades_known_weather_for_unknown() -> None:
    """Pushing checkpoints past the forecast's end must not count as avoiding the storm."""
    baseline = HosSchedule(DEPARTURE, PROFILE)
    stormy = storm((700, 800), (21, 27))

    def forecast_ends_at_hour_24(schedule: HosSchedule) -> Verdict:
        verdict = stormy(schedule)
        late = sum(
            10.0
            for mile in checkpoints(schedule)
            if (schedule.wallclock_at(mile) - DEPARTURE) / timedelta(hours=1) >= 24
        )
        totals = dict(verdict.summary.miles_by_level)
        totals[Level.LOW] = totals.get(Level.LOW, 0.0) - late
        totals[None] = late
        totals = {k: v for k, v in totals.items() if v > 0}
        return Verdict(RouteSummary("A", totals, schedule.total_seconds))

    _, verdict = plan_rests(baseline, forecast_ends_at_hour_24)
    assert verdict.summary.miles(None) <= forecast_ends_at_hour_24(baseline).summary.miles(None)


def test_ties_prefer_a_rest_not_parked_in_high_weather() -> None:
    """ARCHITECTURE §5.5: ties prefer a rest location that is not High or worse."""
    baseline = HosSchedule(DEPARTURE, PROFILE)
    calm = storm((0, 0), (0, 0))

    def parked_in_wind_unless_moved(schedule: HosSchedule) -> Verdict:
        verdict = calm(schedule)
        return Verdict(verdict.summary, parked_badly=not schedule.rests)

    planned, verdict = plan_rests(baseline, parked_in_wind_unless_moved)
    assert planned.rests and not verdict.parked_badly


def test_every_rest_choice_is_searched() -> None:
    """13 start times (0–6 h earlier in 30 min steps) times 6 lengths, less "no change"."""
    assert len(CHOICES) == 13 * 6 - 1
    assert rest_count(HosSchedule(DEPARTURE, PROFILE)) == 1


def test_second_rest_is_planned_after_the_first() -> None:
    """Rests are planned in order; a later rest can change once earlier ones are set."""
    profile = TimeProfile.proportional(2400, 40 * H)  # three rests
    baseline = HosSchedule(DEPARTURE, profile)
    assert rest_count(baseline) == 3
    second_rest_end = [e for e in baseline.events if e.activity is Activity.REST_10][1].end
    hour = (second_rest_end - DEPARTURE) / timedelta(hours=1)
    mile = next(e for e in baseline.events if e.start == second_rest_end).start_mile
    assess = storm((mile + 10, mile + 100), (hour, hour + 3))
    planned, verdict = plan_rests(baseline, assess)
    assert severe_miles(assess(baseline)) > 0 and severe_miles(verdict) == 0
    assert len(planned.rests) >= 2
