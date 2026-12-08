"""Plan each route's rests around the weather, then rank the routes (ARCHITECTURE.md §5.5)."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from services.domain import hos_rules
from services.domain.hos import HosSchedule
from services.domain.hour_selection import HourlySeries
from services.domain.ranking import Outcome, RouteSummary, rank
from services.domain.rest_planner import plan_rests
from services.domain.schedule import ContinuousDriving, Schedule
from services.planning.evaluator import RouteEvaluator
from services.planning.models import (
    LaterDeparture,
    MilesByLevel,
    Notice,
    Plan,
    PreparedPlan,
    RouteResult,
    ScheduleKind,
    ScheduleSummary,
    WeatherSource,
)
from services.planning.trip import Trip


def _summary(
    kind: ScheduleKind, schedule: Schedule, summary: RouteSummary, length_mi: float
) -> ScheduleSummary:
    return ScheduleSummary(
        kind=kind,
        arrival=schedule.wallclock_at(length_mi),
        total_seconds=schedule.total_seconds,
        miles_by_level=MilesByLevel.from_totals(summary.miles_by_level),
        average_risk=summary.average_risk,
        group=summary.group,
    )


def _route(
    evaluator: RouteEvaluator, trip: Trip, planning: bool
) -> tuple[RouteResult, RouteSummary]:
    prepared = evaluator.prepared
    profile, length = prepared.route.profile, prepared.route.length_mi
    baseline = HosSchedule(trip.departure, profile, trip.driver)
    if planning:
        planned, verdict = plan_rests(baseline, evaluator.verdict)
    else:
        planned, verdict = baseline, evaluator.verdict(baseline)
    continuous = ContinuousDriving(trip.departure, profile)
    summary = verdict.summary
    result = RouteResult(
        id=prepared.id,
        provider=prepared.route.provider,
        geometry=prepared.geometry,
        length_mi=length,
        total_seconds=planned.total_seconds,
        arrival=planned.wallclock_at(length),
        miles_by_level=MilesByLevel.from_totals(summary.miles_by_level),
        average_risk=summary.average_risk,
        group=summary.group,
        checkpoints=evaluator.checkpoints(planned),
        driving_seconds=profile.total_seconds,
        stops=evaluator.stops(planned),
        alternatives=(
            _summary(ScheduleKind.PLANNED, planned, summary, length),
            _summary(ScheduleKind.DRIVE_TO_LIMIT, baseline, evaluator.summary(baseline), length),
            _summary(ScheduleKind.CONTINUOUS, continuous, evaluator.summary(continuous), length),
        ),
    )
    return result, summary


def _later_departure(evaluators: list[RouteEvaluator], trip: Trip) -> LaterDeparture | None:
    """The first departure, in hourly steps up to 12 h later, with a route that isn't blocked.

    Each route drives to the limit from the later start; the driver's clocks run on while
    they wait. Planning the trip again from that time plans its rests.
    """
    delay = hos_rules.DELAY_STEP_S
    while delay <= hos_rules.DELAY_MAX_S:
        departure = trip.departure + timedelta(seconds=delay)
        driver = trip.driver.after_waiting(delay)
        ranking = rank(
            [
                e.summary(HosSchedule(departure, e.prepared.route.profile, driver))
                for e in evaluators
            ]
        )
        if ranking.outcome is not Outcome.ALL_BLOCKED:
            return LaterDeparture(departure, delay, ranking.order[0])
        delay += hos_rules.DELAY_STEP_S
    return None


def score(
    prepared: PreparedPlan,
    series: Sequence[HourlySeries | None] | None,
    source: WeatherSource,
    *,
    now: datetime,
    timings_ms: dict[str, int],
    extra_notices: tuple[Notice, ...] = (),
) -> Plan:
    trip = prepared.trip
    evaluators = [RouteEvaluator(r, series, trip.cargo_lb, now) for r in prepared.routes]
    # Without any weather every schedule is equally Unknown; there is nothing to plan around.
    planning = series is not None and any(one is not None for one in series)
    scored = [_route(evaluator, trip, planning) for evaluator in evaluators]
    ranking = rank([summary for _, summary in scored])
    later = _later_departure(evaluators, trip) if ranking.outcome is Outcome.ALL_BLOCKED else None
    return Plan(
        prepare_id=prepared.id,
        trip=trip,
        routes=tuple(result for result, _ in scored),
        ranking=ranking,
        notices=prepared.notices + extra_notices,
        routing_provider=prepared.routing_provider,
        weather_source=source,
        timings_ms={"routing": prepared.routing_ms, **timings_ms},
        later_departure=later,
    )
