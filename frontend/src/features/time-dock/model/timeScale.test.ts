import { expect, it } from "vitest";

import { hourLabel, startOf, ticks } from "./timeScale";

const START = startOf("2026-12-08T15:20:00Z");

it("starts the slider at the departure's hour", () => {
  expect(new Date(START).toISOString()).toBe("2026-12-08T15:00:00.000Z");
});

it("labels the axis every 6 hours in the starting town's time", () => {
  const axis = ticks(START, "America/Chicago");
  expect(axis).toHaveLength(9);
  expect(axis[0]).toEqual({ hour: 0, label: "Tue 9 AM" });
  expect(axis[8]).toEqual({ hour: 48, label: "Thu 9 AM" });
});

it("says how far the slider is from departure", () => {
  expect(hourLabel(START, 0, "America/Chicago")).toBe("Tue, 9:00 AM CST, departure");
  expect(hourLabel(START, 5, "America/Chicago")).toBe("Tue, 2:00 PM CST, departure + 5 h");
});
