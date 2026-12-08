"""Fixtures shared across test packages."""

from collections.abc import Iterator

import pytest
import respx
import time_machine
from django.core.cache import cache

from tests.support import NOW, fixture


@pytest.fixture(autouse=True)
def no_retry_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retries still happen; tests just don't wait for the backoff."""
    monkeypatch.setattr("services.infra.http.time.sleep", lambda _seconds: None)


@pytest.fixture
def frozen_and_clean() -> Iterator[None]:
    """A fixed clock and an empty cache."""
    cache.clear()
    with time_machine.travel(NOW, tick=False):
        yield
    cache.clear()


@pytest.fixture
def providers() -> Iterator[respx.MockRouter]:
    """Recorded TomTom and OSRM answers, and NWS answering 404 (no data) unless a test says
    otherwise. Routes are named "tomtom", "osrm" and "nws"."""
    with respx.mock(assert_all_called=False) as mock:
        mock.get(url__startswith="https://api.tomtom.com/", name="tomtom").respond(
            json=fixture("tomtom/chicago_denver.json")
        )
        mock.get(url__startswith="https://router.project-osrm.org/", name="osrm").respond(
            json=fixture("osrm/chicago_denver.json")
        )
        mock.get(url__startswith="https://api.weather.gov/", name="nws").respond(404)
        yield mock
