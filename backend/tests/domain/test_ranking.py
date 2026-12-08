"""The brief's route preference, applied in order."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from services.domain.ranking import Criterion, Outcome, RouteSummary, rank
from services.domain.types import Level

L, M, H, S, N = Level.LOW, Level.MODERATE, Level.HIGH, Level.SEVERE, Level.NO_TRAVEL
HOUR = 3_600.0


def route(route_id: str, hours: float = 10, length: float = 600, **miles: float) -> RouteSummary:
    """``miles`` by level name (low/moderate/high/severe/no_travel/unknown); the rest is Low."""
    names = {"moderate": M, "high": H, "severe": S, "no_travel": N, "unknown": None}
    by_level: dict[Level | None, float] = {names[k]: v for k, v in miles.items()}
    by_level[L] = length - sum(miles.values())
    return RouteSummary(route_id, by_level, hours * HOUR)


def test_fewest_severe_miles_wins_first() -> None:
    result = rank([route("A", severe=20, hours=8), route("B", severe=5, high=200, hours=14)])
    assert result.order == ("B", "A")
    assert result.why[0].criterion is Criterion.SEVERE_MILES
    assert (result.why[0].leader_value, result.why[0].other_value) == (5, 20)


def test_then_fewest_high_miles() -> None:
    result = rank([route("A", severe=5, high=40), route("B", severe=5, high=10, hours=12)])
    assert result.recommended == "B"
    assert result.why[0].criterion is Criterion.HIGH_MILES


def test_then_lowest_average_risk() -> None:
    result = rank([route("A", moderate=300), route("B", moderate=100, hours=11)])
    assert result.recommended == "B"
    assert result.why[0].criterion is Criterion.AVERAGE_RISK


def test_then_shortest_travel_time() -> None:
    result = rank([route("A", hours=12), route("B", hours=10)])
    assert result.recommended == "B"
    assert result.why[0].criterion is Criterion.TRAVEL_TIME


def test_severe_miles_equal_at_a_tenth_of_a_mile_fall_through() -> None:
    result = rank([route("A", severe=10.01, hours=9), route("B", severe=10.04, hours=10)])
    assert result.recommended == "A"
    assert result.why[0].criterion is Criterion.TRAVEL_TIME


def test_identical_routes_tie_and_keep_input_order() -> None:
    result = rank([route("A"), route("B")])
    assert result.order == ("A", "B")
    assert result.why[0].criterion is Criterion.TIE


def test_any_no_travel_mile_blocks_a_route() -> None:
    result = rank([route("A", no_travel=0.5, hours=5), route("B", severe=300, hours=20)])
    assert result.order == ("B", "A")
    assert result.why[0].criterion is Criterion.BLOCKED
    assert result.why[0].other_value == 0.5


def test_insufficient_data_ranks_after_assessed_and_before_blocked() -> None:
    result = rank(
        [
            route("blocked", no_travel=10),
            route("unknown", unknown=200),
            route("assessed", severe=100),
        ]
    )
    assert result.order == ("assessed", "unknown", "blocked")
    assert [c.criterion for c in result.why] == [Criterion.INSUFFICIENT_DATA, Criterion.BLOCKED]


def test_exactly_25_percent_unassessed_is_still_assessed() -> None:
    assert rank([route("A", unknown=150, length=600)]).outcome is Outcome.RECOMMENDED


def test_unknown_miles_are_left_out_of_the_average() -> None:
    summary = route("A", unknown=100, severe=100, length=200)
    assert summary.average_risk == S


def test_all_blocked_recommends_nothing() -> None:
    result = rank([route("A", no_travel=10), route("B", no_travel=5)])
    assert result.outcome is Outcome.ALL_BLOCKED
    assert result.recommended is None
    # No Travel miles count as 4 in the average, so the less blocked route still leads.
    assert result.order == ("B", "A")


def test_only_insufficient_data_recommends_nothing() -> None:
    result = rank([route("A", unknown=600), route("B", unknown=300)])
    assert result.outcome is Outcome.INSUFFICIENT_DATA
    assert result.recommended is None
    assert result.order == ("B", "A")


def test_fully_unknown_route_has_no_average() -> None:
    assert route("A", unknown=600).average_risk is None


def test_nothing_to_rank() -> None:
    with pytest.raises(ValueError, match="nothing to rank"):
        rank([])


def test_zero_length_route_is_rejected() -> None:
    with pytest.raises(ValueError, match="non-zero length"):
        RouteSummary("A", {}, 0)


summaries = st.builds(
    lambda i, sev, high, nt, unk, h: route(
        i, hours=h, severe=sev, high=high, no_travel=nt, unknown=unk
    ),
    st.uuids().map(str),
    st.floats(0, 100),
    st.floats(0, 100),
    st.sampled_from([0.0, 0.0, 5.0]),
    st.sampled_from([0.0, 50.0, 300.0]),
    st.floats(1, 40),
)


@given(st.lists(summaries, min_size=1, max_size=6))
def test_a_recommendation_is_never_blocked_or_short_of_data(routes: list[RouteSummary]) -> None:
    result = rank(routes)
    by_id = {r.route_id: r for r in routes}
    if result.recommended is not None:
        chosen = by_id[result.recommended]
        assert chosen.miles(N) == 0
        assert chosen.unassessed_share <= 0.25
    else:
        assert all(r.miles(N) > 0 or r.unassessed_share > 0.25 for r in routes)


def test_a_route_with_no_assessed_miles_reports_no_average_not_infinity() -> None:
    result = rank([route("A", unknown=200), route("B", unknown=600)])
    assert result.why[0].criterion is Criterion.AVERAGE_RISK
    assert (result.why[0].leader_value, result.why[0].other_value) == (0.0, None)
