from datetime import UTC, datetime, timedelta

import pytest

from services.domain.schedule import ContinuousDriving, TimeProfile

# 0–100 mi at 50 mph, then 100–200 mi at 25 mph.
PROFILE = TimeProfile((0.0, 100.0, 200.0), (0.0, 7_200.0, 21_600.0))


@pytest.mark.parametrize(
    ("mile", "seconds"),
    [(0, 0), (50, 3_600), (100, 7_200), (150, 14_400), (200, 21_600), (-5, 0), (250, 21_600)],
)
def test_seconds_interpolate_within_segments_and_clamp_at_ends(mile: float, seconds: float) -> None:
    assert PROFILE.seconds_at(mile) == pytest.approx(seconds)


def test_duplicate_mile_uses_the_later_time() -> None:
    # A stop at mile 100 that adds 10 minutes without moving.
    profile = TimeProfile((0.0, 100.0, 100.0, 200.0), (0.0, 7_200.0, 7_800.0, 15_000.0))
    assert profile.seconds_at(100) == 7_800


def test_proportional_profile_is_constant_speed() -> None:
    profile = TimeProfile.proportional(300, 18_000)
    assert profile.seconds_at(150) == 9_000
    assert (profile.length_mi, profile.total_seconds) == (300, 18_000)


@pytest.mark.parametrize(
    ("miles", "seconds", "message"),
    [
        ((0.0,), (0.0,), "at least two"),
        ((0.0, 1.0), (0.0,), "at least two"),
        ((1.0, 2.0), (0.0, 60.0), "starts at mile 0"),
        ((0.0, 2.0, 1.0), (0.0, 60.0, 120.0), "never goes backwards"),
        ((0.0, 1.0), (0.0, -1.0), "never goes backwards"),
        ((0.0, 0.0), (0.0, 60.0), "non-zero length"),
    ],
)
def test_invalid_profiles_are_rejected(
    miles: tuple[float, ...], seconds: tuple[float, ...], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        TimeProfile(miles, seconds)


def test_continuous_driving_eta_is_departure_plus_driving_time() -> None:
    departure = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)
    schedule = ContinuousDriving(departure, PROFILE)
    assert schedule.wallclock_at(150) == departure + timedelta(hours=4)
    assert schedule.total_seconds == 21_600
