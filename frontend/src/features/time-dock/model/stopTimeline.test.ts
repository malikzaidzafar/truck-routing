import { expect, it } from "vitest";

import { PLAN } from "../../../test/fixtures";
import { stopTimeline } from "./stopTimeline";
import { startOf } from "./timeScale";

it("places the trip and its stops on the 48-hour axis", () => {
  const route = PLAN.routes[0];
  if (!route) throw new Error("fixture has routes");
  const departure = PLAN.trip.departure; // 15:00; the axis starts there too
  const { trip, stops } = stopTimeline(route, departure, startOf(departure));
  // Arrival is 17 h after departure.
  expect(trip?.left).toBe(0);
  expect(trip?.width).toBeCloseTo((17 / 48) * 100);
  const hours = (percent: number) => Math.round((percent / 100) * 48 * 10) / 10;
  expect(stops.map((s) => [s.activity, hours(s.left), hours(s.width)])).toEqual([
    ["break_30", 8, 0.5],
    ["rest_10", 11.5, 10],
  ]);
});

it("drops stops outside the axis and clips those crossing its end", () => {
  const route = PLAN.routes[0];
  if (!route) throw new Error("fixture has routes");
  const late = startOf("2026-12-07T05:00:00Z");
  const { trip, stops } = stopTimeline(route, PLAN.trip.departure, late);
  // Axis runs to 2026-12-09T05:00: the break fits, the rest is cut at the axis end.
  expect(stops.map((s) => s.activity)).toEqual(["break_30", "rest_10"]);
  expect((stops[1]?.left ?? 0) + (stops[1]?.width ?? 0)).toBe(100);
  expect(trip?.left).toBeGreaterThan(0);
  expect(stopTimeline(route, PLAN.trip.departure, startOf("2026-12-01T00:00:00Z")).stops).toEqual(
    [],
  );
});
