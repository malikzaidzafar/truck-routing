import pytest

from services.domain.geo import (
    bearing_deg,
    corridor_grid,
    cumulative_miles,
    destination,
    distance_mi,
    positions_at,
    simplify,
)

CHICAGO = (41.8781, -87.6298)
DENVER = (39.7392, -104.9903)


def test_chicago_to_denver_great_circle_distance() -> None:
    assert distance_mi(CHICAGO, DENVER) == pytest.approx(920, abs=5)


def test_same_point_is_zero_miles() -> None:
    assert distance_mi(CHICAGO, CHICAGO) == 0


@pytest.mark.parametrize(
    ("to", "bearing"),
    [((1.0, 0.0), 0), ((0.0, 1.0), 90), ((-1.0, 0.0), 180), ((0.0, -1.0), 270)],
    ids=["north", "east", "south", "west"],
)
def test_bearings_from_the_origin(to: tuple[float, float], bearing: float) -> None:
    assert bearing_deg((0.0, 0.0), to) == pytest.approx(bearing)


def test_cumulative_miles_add_up_segment_by_segment() -> None:
    points = [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)]
    totals = cumulative_miles(points)
    assert totals[0] == 0
    assert totals[2] == pytest.approx(2 * totals[1])


EAST_LINE = [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)]
LENGTH = cumulative_miles(EAST_LINE)[-1]


def test_position_halfway_along_a_line() -> None:
    [((lat, lon), bearing)] = positions_at(EAST_LINE, [LENGTH / 2])
    assert (lat, lon) == pytest.approx((0.0, 1.0))
    assert bearing == pytest.approx(90)


def test_positions_outside_the_line_clamp_to_its_ends() -> None:
    before, after = positions_at(EAST_LINE, [-5.0, 10_000.0])
    assert before[0] == pytest.approx((0.0, 0.0))
    assert after[0] == pytest.approx((0.0, 2.0))


def test_duplicate_points_at_either_end_keep_the_real_bearing() -> None:
    line = [(0.0, 0.0), *EAST_LINE, (0.0, 2.0)]
    for (_, lon), bearing in positions_at(line, [-1.0, 0.0, LENGTH, LENGTH + 1]):
        assert bearing == pytest.approx(90)
        assert 0.0 <= lon <= 2.0


def test_zero_length_route_is_rejected() -> None:
    with pytest.raises(ValueError, match="non-zero length"):
        positions_at([CHICAGO, CHICAGO], [0.0])


@pytest.mark.parametrize("bearing", [0, 90, 225, 300])
def test_destination_is_the_requested_distance_and_bearing_away(bearing: float) -> None:
    end = destination(CHICAGO, bearing, 100)
    assert distance_mi(CHICAGO, end) == pytest.approx(100)
    assert bearing_deg(CHICAGO, end) == pytest.approx(bearing, abs=0.01)


def test_destination_wraps_across_the_antimeridian() -> None:
    # 100 mi is ~1.45 degrees of longitude at the equator: 179.9 + 1.45 wraps to -178.65.
    assert destination((0.0, 179.9), 90, 100)[1] == pytest.approx(-178.65, abs=0.01)


def test_simplify_drops_points_on_a_straight_line() -> None:
    line = [(0.0, i / 10) for i in range(11)]
    assert simplify(line, 1500) == [(0.0, 0.0), (0.0, 1.0)]


def test_simplify_keeps_corners() -> None:
    corner = [(0.0, 0.0), (0.0, 0.5), (0.0, 1.0), (0.5, 1.0), (1.0, 1.0)]
    assert simplify(corner, 1500) == [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]


def test_simplify_loosens_until_under_the_limit() -> None:
    zigzag = [(i % 2 * 0.01, i * 0.01) for i in range(200)]
    result = simplify(zigzag, 20)
    assert len(result) <= 20
    assert result[0] == zigzag[0] and result[-1] == zigzag[-1]


def test_simplify_handles_a_loop_back_to_the_start() -> None:
    loop = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0)]
    assert simplify(loop, 1500) == loop


def test_simplify_needs_room_for_two_points() -> None:
    with pytest.raises(ValueError, match="two points"):
        simplify([(0.0, 0.0), (1.0, 1.0)], 1)


EAST_WEST = [[(40.0, -100.0 + i * 0.1) for i in range(51)]]  # ~265 mi along 40°N


def test_corridor_points_lie_within_the_radius_of_the_line() -> None:
    points = corridor_grid(EAST_WEST, radius_mi=25, max_points=300, start_spacing_deg=0.05)
    assert 0 < len(points) <= 300
    assert all(min(distance_mi(p, v) for v in EAST_WEST[0]) <= 25 for p in points)


def test_corridor_covers_both_sides_of_the_line() -> None:
    points = corridor_grid(EAST_WEST, radius_mi=25, max_points=300, start_spacing_deg=0.05)
    assert min(p[0] for p in points) < 39.8 and max(p[0] for p in points) > 40.2


def test_corridor_coarsens_until_it_fits() -> None:
    fine = corridor_grid(EAST_WEST, radius_mi=25, max_points=10_000, start_spacing_deg=0.05)
    coarse = corridor_grid(EAST_WEST, radius_mi=25, max_points=50, start_spacing_deg=0.05)
    assert len(coarse) <= 50 < len(fine)


def test_no_lines_no_corridor() -> None:
    assert corridor_grid([], radius_mi=25, max_points=10, start_spacing_deg=0.05) == []


def test_corridor_needs_room_for_a_point() -> None:
    with pytest.raises(ValueError, match="at least one point"):
        corridor_grid(EAST_WEST, radius_mi=25, max_points=0, start_spacing_deg=0.05)
