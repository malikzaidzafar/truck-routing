/** Small, complete API answers for component tests. */
import type { Checkpoint, Plan, Route, ScheduleSummary, Stop } from "../api/types";

const CALM = {
  wind_mph: 12,
  gust_mph: 20,
  wind_direction_deg: 270,
  rain_in_hr: 0,
  snow_in_hr: 0,
  temperature_f: 30,
};

function checkpoint(mile: number, level: number | null, lon: number): Checkpoint {
  return {
    mile,
    point: [41, lon],
    bearing_deg: 270,
    timezone: "America/Chicago",
    covered_mi: 25,
    eta: "2026-12-08T18:00:00Z",
    lead_hours: 3,
    conditions: CALM,
    level,
    causes: [],
    advisories: [],
  };
}

function stop(activity: string, start: string, end: string, mile: number): Stop {
  return {
    activity,
    start,
    end,
    mile,
    point: [41, -95],
    timezone: "America/Chicago",
    level: activity === "rest_10" ? 0 : null,
    advisories: [],
    earlier_s: 0,
    extra_s: 0,
  };
}

function summary(kind: string, hours: number, severe: number): ScheduleSummary {
  return {
    kind,
    arrival: "2026-12-09T08:00:00Z",
    total_seconds: hours * 3600,
    miles_by_level: { low: 1000 - severe, moderate: 0, high: 0, severe, no_travel: 0, unknown: 0 },
    average_risk: severe / 1000,
    group: "assessed",
  };
}

function route(id: string, severe: number, hours: number): Route {
  return {
    id,
    provider: "tomtom",
    geometry: [
      [41.88, -87.62],
      [41, -95],
      [39.74, -104.98],
    ],
    length_mi: 1000,
    total_seconds: hours * 3600,
    arrival: "2026-12-09T08:00:00Z",
    miles_by_level: { low: 1000 - severe, moderate: 0, high: 0, severe, no_travel: 0, unknown: 0 },
    average_risk: severe / 1000,
    group: "assessed",
    checkpoints: [checkpoint(0, 0, -87.62), checkpoint(25, severe ? 3 : 0, -88)],
    driving_seconds: (hours - 10.5) * 3600,
    stops: [
      stop("break_30", "2026-12-08T23:00:00Z", "2026-12-08T23:30:00Z", 480),
      stop("rest_10", "2026-12-09T02:30:00Z", "2026-12-09T12:30:00Z", 660),
    ],
    alternatives: [
      summary("planned", hours, severe),
      summary("drive_to_limit", hours, severe),
      summary("continuous", hours - 10.5, severe),
    ],
  };
}

export const PLAN: Plan = {
  prepare_id: "0123456789abcdef01234567",
  trip: {
    origin: { label: "Chicago, IL", lat: 41.88, lon: -87.62 },
    destination: { label: "Denver, CO", lat: 39.74, lon: -104.98 },
    departure: "2026-12-08T15:00:00Z",
    cargo_lb: 42000,
    gross_weight_lb: 77000,
    interval_mi: 25,
  },
  routes: [route("A", 42, 15), route("B", 0, 16)],
  ranking: {
    order: ["B", "A"],
    outcome: "recommended",
    recommended: "B",
    why: [{ route_id: "A", criterion: "severe_miles", leader_value: 0, other_value: 42 }],
  },
  notices: ["weather_fallback"],
  routing_provider: "tomtom",
  weather_source: "nws",
  timings_ms: {},
  later_departure: null,
};

export const PREPARED = {
  prepare_id: PLAN.prepare_id,
  routes: [],
  weather_request: {
    url: "https://api.open-meteo.com/v1/forecast",
    params: { hourly: "rain" },
    points: [[41.9, -87.6]],
    batch_size: 200,
  },
  plan: null,
};
