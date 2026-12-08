import { describe, expect, it } from "vitest";

import type { Plan, Route } from "../../../api/types";
import { PLAN } from "../../../test/fixtures";
import { laterDepartureText, restPlanText } from "./scheduleCopy";

const base = PLAN.routes[0] as Route;

function withPlan(severe: { planned: number; baseline: number }, seconds: number[]): Route {
  const [planned = 0, baseline = 0] = seconds;
  const summary = (kind: string, total: number, s: number) => ({
    ...(base.alternatives[0] as Route["alternatives"][number]),
    kind,
    total_seconds: total,
    miles_by_level: { ...base.miles_by_level, severe: s },
  });
  return {
    ...base,
    stops: base.stops.map((stop) =>
      stop.activity === "rest_10" ? { ...stop, earlier_s: 1800, extra_s: 7200 } : stop,
    ),
    alternatives: [
      summary("planned", planned, severe.planned),
      summary("drive_to_limit", baseline, severe.baseline),
    ],
  };
}

describe("rest plan text", () => {
  it("names the moved rest, what it avoids and what it costs", () => {
    const route = withPlan({ planned: 0, baseline: 63 }, [30 * 3600, 28 * 3600]);
    expect(restPlanText(route)).toBe(
      "Rest stop at mile 660 from Tue, 8:30 PM CST to Wed, 6:30 AM CST: 30 min earlier and 2 h longer than driving to the limit. Avoids 63 Severe miles, and adds 2 h.",
    );
  });

  it("says so when the change only saves time", () => {
    const route = withPlan({ planned: 0, baseline: 0 }, [24.5 * 3600, 25 * 3600]);
    expect(restPlanText(route)).toMatch(/Same risk, and arrives 30 min sooner\.$/);
  });

  it("is silent when no rest moved", () => {
    expect(restPlanText(base)).toBeNull();
  });
});

it("suggests the first later departure when every route is blocked", () => {
  const plan: Plan = {
    ...PLAN,
    later_departure: { departure: "2026-12-08T19:00:00Z", delay_seconds: 4 * 3600, route_id: "B" },
  };
  expect(laterDepartureText(plan, "America/Chicago")).toBe(
    "Route B has no No Travel miles if you leave 4 h later: Tue, 1:00 PM CST.",
  );
  expect(laterDepartureText(PLAN, "America/Chicago")).toBeNull();
});
