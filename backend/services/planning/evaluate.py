"""Step two of a plan: score the prepared routes with the weather the browser fetched.

Public entry point for the API: ``evaluate_plan``.
"""

import re
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from django.core.cache import cache

from services.domain.hour_selection import HourlySeries
from services.infra.errors import NotFound
from services.planning.models import Notice, Plan, PreparedPlan, WeatherSource
from services.planning.prepare import prepared_key
from services.planning.score import score
from services.weather import nws
from services.weather.openmeteo import parse_all, window

PREPARE_ID = re.compile(r"[0-9a-f]{24}")


def _fallback(prepared: PreparedPlan) -> tuple[list[HourlySeries | None] | None, Notice]:
    """NWS for every weather point; Unknown everywhere if NWS has nothing either."""
    start, hours = window(prepared.weather)
    series = nws.fetch_series(list(prepared.weather.points), start, hours)
    if any(series):
        return series, Notice.WEATHER_FALLBACK
    return None, Notice.WEATHER_UNAVAILABLE


def evaluate_plan(*, prepare_id: str, weather: list[Any] | None) -> Plan:
    """``weather`` is Open-Meteo's answers in request order, or None when the browser
    couldn't get them (e.g. its quota ran out); then NWS fills in where it can."""
    prepared: PreparedPlan | None = (
        cache.get(prepared_key(prepare_id)) if PREPARE_ID.fullmatch(prepare_id) else None
    )
    if prepared is None:
        raise NotFound("This plan has expired. Plan the trip again.")
    started = perf_counter()
    series: list[HourlySeries | None] | None
    notices: tuple[Notice, ...] = ()
    if weather is not None:
        series, source = list(parse_all(weather, prepared.weather)), WeatherSource.BROWSER
    else:
        series, notice = _fallback(prepared)
        source = WeatherSource.NONE if series is None else WeatherSource.NWS
        notices = (notice,)
    weather_ms = round((perf_counter() - started) * 1000)
    started = perf_counter()
    plan = score(
        prepared, series, source, now=datetime.now(UTC), timings_ms={}, extra_notices=notices
    )
    plan.timings_ms.update(weather=weather_ms, scoring=round((perf_counter() - started) * 1000))
    return plan
