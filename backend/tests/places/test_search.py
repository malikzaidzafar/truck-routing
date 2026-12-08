import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import respx
from django.core.cache import cache

from services.infra.errors import ValidationFailed
from services.places.search import NOMINATIM_URL, PHOTON_URL, suggest_places, timezone_at
from services.places.us_states import postal_code

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def empty_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@respx.mock
def test_springfield_is_labelled_by_state() -> None:
    respx.get(PHOTON_URL).respond(json=fixture("photon/springfield_places.json"))
    labels = [p.label for p in suggest_places("Springfield")]
    assert labels[:4] == [
        "Springfield, IL",
        "Springfield, MA",
        "Springfield, MO",
        "Springfield, OH",
    ]
    assert len(labels) == len(set(labels))


@respx.mock
def test_places_carry_their_time_zone() -> None:
    respx.get(PHOTON_URL).respond(json=fixture("photon/springfield_places.json"))
    by_label = {p.label: p for p in suggest_places("Springfield")}
    assert by_label["Springfield, IL"].timezone == "America/Chicago"
    assert by_label["Springfield, OR"].timezone == "America/Los_Angeles"


@respx.mock
def test_non_us_and_non_settlement_results_are_dropped() -> None:
    body = {
        "features": [
            {
                "geometry": {"coordinates": [-0.1, 51.5]},
                "properties": {"name": "London", "countrycode": "GB", "osm_value": "city"},
            },
            {
                "geometry": {"coordinates": [-96.0, 41.0]},
                "properties": {
                    "name": "Springfield Creek",
                    "countrycode": "US",
                    "osm_value": "stream",
                    "state": "Nebraska",
                },
            },
            {
                "geometry": {"coordinates": [-96.0, 41.0]},
                "properties": {
                    "name": "Nowhere",
                    "countrycode": "US",
                    "osm_value": "town",
                    "state": "Atlantis",
                },
            },
        ]
    }
    respx.get(PHOTON_URL).respond(json=body)
    assert suggest_places("anything") == []


@respx.mock
def test_nominatim_answers_when_photon_fails() -> None:
    respx.get(PHOTON_URL).respond(503)
    respx.get(NOMINATIM_URL).respond(json=fixture("nominatim/springfield.json"))
    places = suggest_places("Springfield")
    assert places[0].label == "Springfield, IL"
    assert places[0].timezone == "America/Chicago"


@respx.mock
def test_repeat_queries_come_from_the_cache() -> None:
    route = respx.get(PHOTON_URL).respond(json=fixture("photon/springfield_places.json"))
    first = suggest_places("Springfield")
    assert suggest_places("  springfield ") == first
    assert route.call_count == 1


@pytest.mark.parametrize("query", ["", "a", "   x  ", "x" * 101])
def test_query_length_is_validated(query: str) -> None:
    with pytest.raises(ValidationFailed):
        suggest_places(query)


def test_points_at_sea_fall_back_to_utc() -> None:
    assert timezone_at(0.0, -140.0).startswith(("Etc/", "UTC"))


@pytest.mark.parametrize(
    ("state", "code"), [("Illinois", "IL"), ("MA", "MA"), ("Atlantis", None), (None, None)]
)
def test_postal_codes_from_either_form(state: str | None, code: str | None) -> None:
    assert postal_code(state) == code


@respx.mock
def test_nominatim_skips_results_that_are_not_towns() -> None:
    respx.get(PHOTON_URL).respond(503)
    county = {"addresstype": "county", "lat": "39.8", "lon": "-89.6", "address": {}}
    respx.get(NOMINATIM_URL).respond(json=[county])
    assert suggest_places("Sangamon") == []
