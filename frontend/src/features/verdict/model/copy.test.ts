import { describe, expect, it } from "vitest";

import type { Plan } from "../../../api/types";
import { verdictText, whyText } from "./copy";

const miles = { low: 900, moderate: 100, high: 0, severe: 0, no_travel: 0, unknown: 0 };

function plan(outcome: string, recommended: string | null, severe = 0): Plan {
  return {
    ranking: { outcome, recommended, order: ["B", "A"], why: [] },
    routes: [{ id: "B", miles_by_level: { ...miles, severe } }],
  } as unknown as Plan;
}

describe("verdictText", () => {
  it("names the recommended route", () => {
    expect(verdictText(plan("recommended", "B"))).toEqual({
      headline: "Take Route B",
      detail: "No Severe or High miles on the way.",
    });
  });

  it("says when the best route is still risky", () => {
    expect(verdictText(plan("recommended", "B", 12.5)).detail).toBe(
      "The least risky route, but it still has 12.5 Severe and 0 High miles.",
    );
  });

  it("recommends nothing when every route is blocked or unknown", () => {
    expect(verdictText(plan("all_blocked", null)).headline).toBe(
      "Don't drive this trip at this time",
    );
    expect(verdictText(plan("insufficient_data", null)).headline).toBe(
      "Not enough weather data to pick a route",
    );
  });
});

it("explains each comparison by the rule that decided it", () => {
  const why = (criterion: string, leader: number | null, other: number | null) =>
    whyText("B", { route_id: "A", criterion, leader_value: leader, other_value: other });
  expect(why("severe_miles", 0, 42)).toBe("Fewer Severe miles than Route A: 0 against 42.");
  expect(why("travel_time", 55_200, 57_600)).toBe(
    "Same risk as Route A, and faster: 15 h 20 min against 16 h.",
  );
  expect(why("blocked", null, null)).toBe("Route A meets No Travel conditions.");
  expect(why("tie", null, null)).toBe("Route B and Route A are equal on every measure.");
});
