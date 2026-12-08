import pytest
from hypothesis import given
from hypothesis import strategies as st

from services.domain.coverage import checkpoint_miles, covered_miles, miles_by_level
from services.domain.types import Level


def test_checkpoints_every_interval_plus_destination() -> None:
    assert checkpoint_miles(110, 25) == [0, 25, 50, 75, 100, 110]


def test_no_duplicate_when_length_is_a_multiple_of_the_interval() -> None:
    assert checkpoint_miles(100, 25) == [0, 25, 50, 75, 100]


def test_trip_shorter_than_interval_has_origin_and_destination() -> None:
    assert checkpoint_miles(8, 50) == [0, 8]


def test_zero_length_trip_has_one_checkpoint() -> None:
    assert checkpoint_miles(0, 25) == [0]


def test_interval_must_be_positive() -> None:
    with pytest.raises(ValueError, match="positive"):
        checkpoint_miles(100, 0)


def test_each_checkpoint_covers_half_of_each_neighbouring_gap() -> None:
    assert covered_miles([0, 25, 50, 60]) == [12.5, 25, 17.5, 5]


def test_single_checkpoint_covers_nothing() -> None:
    assert covered_miles([0]) == [0]


def test_miles_by_level_keeps_unknown_separate() -> None:
    levels = [Level.LOW, None, Level.SEVERE, Level.LOW]
    assert miles_by_level(levels, [12.5, 25, 17.5, 5]) == {
        Level.LOW: 17.5,
        None: 25,
        Level.SEVERE: 17.5,
    }


@given(
    length=st.floats(min_value=0.1, max_value=3_000, allow_nan=False),
    interval=st.sampled_from([10, 25, 50]),
)
def test_covered_miles_add_up_to_the_route_length(length: float, interval: int) -> None:
    miles = checkpoint_miles(length, interval)
    assert miles[0] == 0 and miles[-1] == length
    assert sum(covered_miles(miles)) == pytest.approx(length)
