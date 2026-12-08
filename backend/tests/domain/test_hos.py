from datetime import UTC, datetime, timedelta

import pytest

from services.domain.hos import Activity, DriverState, HosSchedule, RestChange
from services.domain.schedule import ContinuousDriving, TimeProfile

DEPARTURE = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)
H = 3600.0


def steady(hours: float, mph: float = 60) -> TimeProfile:
    return TimeProfile.proportional(hours * mph, hours * H)


def stops(schedule: HosSchedule) -> list[tuple[Activity, float, float]]:
    """Each non-driving stop as (activity, hours after departure, hours long)."""
    hour = timedelta(hours=1)
    return [
        (e.activity, (e.start - DEPARTURE) / hour, (e.end - e.start) / hour)
        for e in schedule.events
        if e.activity is not Activity.DRIVE
    ]


def driving_hours(schedule: HosSchedule) -> float:
    return sum(
        (e.end - e.start) / timedelta(hours=1)
        for e in schedule.events
        if e.activity is Activity.DRIVE
    )


def test_trips_under_8_hours_of_driving_match_continuous_driving() -> None:
    """ARCHITECTURE §5.4: "Trips under about 8 h of driving are identical to continuous driving."""
    profile = TimeProfile((0.0, 100.0, 400.0), (0.0, 7_200.0, 27_000.0))
    hos, continuous = HosSchedule(DEPARTURE, profile), ContinuousDriving(DEPARTURE, profile)
    for mile in (0, 50, 100, 250, 400):
        assert hos.wallclock_at(mile) == continuous.wallclock_at(mile)
    assert hos.total_seconds == continuous.total_seconds
    assert stops(hos) == []


def test_30_minute_break_after_8_hours_of_driving() -> None:
    """§395.3(a)(3)(ii): a 30-minute interruption after 8 cumulative hours of driving."""
    schedule = HosSchedule(DEPARTURE, steady(10))
    assert stops(schedule) == [(Activity.BREAK_30, 8, 0.5)]
    assert schedule.total_seconds == 10.5 * H
    # Miles after the break arrive 30 minutes later than continuous driving would.
    assert schedule.wallclock_at(540) == DEPARTURE + timedelta(hours=9.5)


def test_11_hours_of_driving_then_a_10_hour_rest() -> None:
    """§395.3(a)(3)(i): no driving beyond 11 hours after 10 consecutive hours off duty."""
    schedule = HosSchedule(DEPARTURE, steady(13))
    assert stops(schedule) == [(Activity.BREAK_30, 8, 0.5), (Activity.REST_10, 11.5, 10)]
    assert schedule.total_seconds == 23.5 * H
    assert driving_hours(schedule) == pytest.approx(13)


def test_the_14_hour_window_is_not_paused_by_breaks() -> None:
    """§395.3(a)(2): no driving beyond the 14th hour after coming on duty."""
    driver = DriverState(driven_s=2 * H, on_duty_s=6 * H)
    schedule = HosSchedule(DEPARTURE, steady(12), driver)
    # Break after 6 more hours (8 driven, 12 on duty); the break uses 30 of the 120 minutes
    # left in the window, so the rest starts 8 h after departure with 3 h of driving unused.
    assert stops(schedule)[:2] == [(Activity.BREAK_30, 6, 0.5), (Activity.REST_10, 8, 10)]


def test_a_10_hour_rest_resets_the_driving_and_window_clocks() -> None:
    """§395.3(a)(1): 10 consecutive hours off duty before driving again."""
    schedule = HosSchedule(DEPARTURE, steady(30))
    rests = [s for s in stops(schedule) if s[0] is Activity.REST_10]
    assert [start for _, start, _ in rests] == [11.5, 33]
    assert driving_hours(schedule) == pytest.approx(30)


def test_a_driver_out_of_hours_rests_before_leaving() -> None:
    """A driver who has already driven 11 hours must rest before the first mile."""
    schedule = HosSchedule(DEPARTURE, steady(2), DriverState(driven_s=11 * H, on_duty_s=12 * H))
    assert stops(schedule) == [(Activity.REST_10, 0, 10)]
    assert schedule.wallclock_at(0) == DEPARTURE + timedelta(hours=10)


def test_70_hour_cycle_ends_in_a_34_hour_restart() -> None:
    """§395.3(b)(2) and (c): 70 hours on duty in 8 days, restarted by 34 hours off duty."""
    schedule = HosSchedule(DEPARTURE, steady(6), DriverState(cycle_s=66 * H))
    assert stops(schedule) == [(Activity.RESTART_34, 4, 34)]
    assert schedule.total_seconds == 40 * H


def test_fuel_stop_every_1000_miles_counts_as_the_break() -> None:
    """Planning convention: a 30-minute fuel stop every 1,000 mi, which is on-duty time
    that isn't driving and so satisfies the 30-minute break."""
    profile = TimeProfile.proportional(1200, 9 * H)  # mile 1,000 comes before the 8th hour
    schedule = HosSchedule(DEPARTURE, profile)
    assert stops(schedule) == [(Activity.FUEL, pytest.approx(7.5), 0.5)]
    fuel = next(e for e in schedule.events if e.activity is Activity.FUEL)
    assert fuel.start_mile == pytest.approx(1000)


def test_no_fuel_stop_within_100_miles_of_the_destination() -> None:
    """The truck doesn't fuel on arrival: 1,000 mi falls 100 mi or less from the end."""
    for length in (1000, 1100):
        schedule = HosSchedule(DEPARTURE, TimeProfile.proportional(length, 7 * H))
        assert stops(schedule) == []


def test_a_rest_may_start_earlier_and_last_longer() -> None:
    """ARCHITECTURE §5.5: a rest may start up to 6 h earlier and be extended."""
    schedule = HosSchedule(DEPARTURE, steady(13), rests=(RestChange(2 * H, 2 * H),))
    assert stops(schedule) == [(Activity.BREAK_30, 8, 0.5), (Activity.REST_10, 9.5, 12)]
    assert schedule.total_seconds == 25.5 * H


def test_eta_at_a_stop_is_the_arrival() -> None:
    schedule = HosSchedule(DEPARTURE, steady(10))
    assert schedule.wallclock_at(480) == DEPARTURE + timedelta(hours=8)
    assert schedule.wallclock_at(9_999) == DEPARTURE + timedelta(hours=10.5)


def test_a_route_with_no_driving_time_arrives_at_departure() -> None:
    schedule = HosSchedule(DEPARTURE, TimeProfile.proportional(1, 0))
    assert schedule.events == ()
    assert schedule.wallclock_at(1) == DEPARTURE
    assert schedule.total_seconds == 0


@pytest.mark.parametrize(
    "make",
    [
        lambda: DriverState(driven_s=-1),
        lambda: RestChange(earlier_s=7 * H),
        lambda: RestChange(extra_s=-1),
    ],
)
def test_invalid_inputs_are_rejected(make: object) -> None:
    with pytest.raises(ValueError):
        make()  # type: ignore[operator]


def test_mile_at_inverts_seconds_at() -> None:
    profile = TimeProfile((0.0, 100.0, 100.0, 200.0), (0.0, 7_200.0, 7_800.0, 15_000.0))
    assert profile.mile_at(3_600) == 50
    assert profile.mile_at(7_500) == 100
    assert profile.mile_at(11_400) == 150
    assert profile.mile_at(99_999) == 200
    assert profile.mile_at(0) == 0


def test_waiting_ten_hours_before_leaving_is_a_full_rest() -> None:
    """§395.3(a)(1): 10 consecutive hours off duty reset the 11- and 14-hour clocks; the
    70-hour cycle keeps its hours."""
    driver = DriverState(driven_s=9 * H, on_duty_s=10 * H, cycle_s=50 * H)
    assert driver.after_waiting(10 * H) == DriverState(cycle_s=50 * H)


def test_a_shorter_wait_runs_the_open_14_hour_window() -> None:
    """The 14-hour window is wall-clock time: waiting off duty does not pause it."""
    driver = DriverState(driven_s=4 * H, on_duty_s=5 * H, cycle_s=20 * H)
    assert driver.after_waiting(3 * H) == DriverState(4 * H, 8 * H, 20 * H)
    assert DriverState().after_waiting(3 * H) == DriverState()
