"""One route under any schedule: the weather and risk at each checkpoint, and at each stop.

Levels are memoised per forecast hour, so the rest planner can try hundreds of schedules
against the series already fetched without assessing the same hour twice.
"""

import math
from bisect import bisect_left
from collections.abc import Sequence
from datetime import datetime

from services.domain.advisories import Advisory, advisories
from services.domain.coverage import miles_by_level
from services.domain.geo import positions_at
from services.domain.hos import Activity, HosSchedule
from services.domain.hour_selection import HOUR, HourlySeries, conditions_at, hours_for
from services.domain.ranking import RouteSummary
from services.domain.rest_planner import Verdict
from services.domain.risk import assess
from services.domain.schedule import Schedule
from services.domain.types import Conditions, Level
from services.planning.models import (
    CheckpointResult,
    PreparedRoute,
    Site,
    StopResult,
)

NO_WEATHER = Conditions(None, None, None, None, None, None)
PARKED = (Activity.REST_10, Activity.RESTART_34)


class RouteEvaluator:
    def __init__(
        self,
        prepared: PreparedRoute,
        series: Sequence[HourlySeries | None] | None,
        load_lb: float,
        now: datetime,
    ) -> None:
        self.prepared = prepared
        self._series = series
        self._load_lb = load_lb
        self._now = now
        self._levels: dict[tuple[int, int, int], Level | None] = {}
        self._site_miles = [site.mile for site in prepared.sites]
        self._covered = [site.covered_mi for site in prepared.sites]

    def _one(self, site: Site) -> HourlySeries | None:
        return self._series[site.weather_index] if self._series else None

    def level_at(self, site: Site, eta: datetime) -> Level | None:
        one = self._one(site)
        if one is None:
            return None
        key = (site.weather_index, *hours_for(one, eta))
        if key not in self._levels:
            self._levels[key] = assess(conditions_at(one, eta), self._load_lb).level
        return self._levels[key]

    def nearest_site(self, mile: float) -> Site:
        i = min(bisect_left(self._site_miles, mile), len(self._site_miles) - 1)
        if i > 0 and mile - self._site_miles[i - 1] < self._site_miles[i] - mile:
            i -= 1
        return self.prepared.sites[i]

    def parked_level(self, mile: float, start: datetime, end: datetime) -> Level | None:
        """The worst known level at the nearest checkpoint, hour by hour while parked."""
        site = self.nearest_site(mile)
        hours = math.ceil((end - start) / HOUR)
        levels = [self.level_at(site, start + HOUR * h) for h in range(hours + 1)]
        known = [level for level in levels if level is not None]
        return max(known, default=None)

    def summary(self, schedule: Schedule) -> RouteSummary:
        levels = [
            self.level_at(site, schedule.wallclock_at(site.mile)) for site in self.prepared.sites
        ]
        totals = miles_by_level(levels, self._covered)
        return RouteSummary(self.prepared.id, totals, schedule.total_seconds)

    def verdict(self, schedule: HosSchedule) -> Verdict:
        parked = (
            self.parked_level(e.start_mile, e.start, e.end)
            for e in schedule.events
            if e.activity in PARKED
        )
        badly = any(level is not None and level >= Level.HIGH for level in parked)
        return Verdict(self.summary(schedule), badly)

    def checkpoints(self, schedule: Schedule) -> tuple[CheckpointResult, ...]:
        results = []
        for site in self.prepared.sites:
            eta = schedule.wallclock_at(site.mile)
            one = self._one(site)
            conditions = conditions_at(one, eta) if one else NO_WEATHER
            assessment = assess(conditions, self._load_lb)
            lead_hours = (eta - self._now) / HOUR
            results.append(
                CheckpointResult(
                    mile=site.mile,
                    point=site.point,
                    bearing_deg=site.bearing_deg,
                    timezone=site.timezone,
                    covered_mi=site.covered_mi,
                    eta=eta,
                    lead_hours=lead_hours,
                    conditions=conditions,
                    level=assessment.level,
                    causes=assessment.causes,
                    advisories=advisories(
                        conditions,
                        road_bearing_deg=site.bearing_deg,
                        load_lb=self._load_lb,
                        lead_hours=lead_hours,
                    ),
                )
            )
        return tuple(results)

    def stops(self, schedule: HosSchedule) -> tuple[StopResult, ...]:
        """Each stop with its place, the nearest checkpoint's time zone and, for rests,
        the weather where the truck is parked."""
        events = [e for e in schedule.events if e.activity is not Activity.DRIVE]
        places = positions_at(list(self.prepared.route.points), [e.start_mile for e in events])
        stops, rest_index = [], 0
        for event, ((lat, lon), _) in zip(events, places, strict=True):
            level, earlier_s, extra_s = None, 0.0, 0.0
            if event.activity in PARKED:
                level = self.parked_level(event.start_mile, event.start, event.end)
            if event.activity is Activity.REST_10:
                if rest_index < len(schedule.rests):
                    change = schedule.rests[rest_index]
                    earlier_s, extra_s = change.earlier_s, change.extra_s
                rest_index += 1
            stops.append(
                StopResult(
                    activity=event.activity,
                    start=event.start,
                    end=event.end,
                    mile=event.start_mile,
                    point=(round(lat, 5), round(lon, 5)),
                    timezone=self.nearest_site(event.start_mile).timezone,
                    level=level,
                    advisories=(
                        (Advisory.PARKED_IN_SEVERE,)
                        if level is not None and level >= Level.HIGH
                        else ()
                    ),
                    earlier_s=earlier_s,
                    extra_s=extra_s,
                )
            )
        return tuple(stops)
