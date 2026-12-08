import { describe, expect, it } from "vitest";

import { formatDuration, formatLocal, utcToZoned, zonedToUtc } from "./time";

describe("zonedToUtc", () => {
  it("reads a wall-clock time in the place's own zone", () => {
    expect(zonedToUtc("2026-12-08T09:00", "America/Chicago").toISOString()).toBe(
      "2026-12-08T15:00:00.000Z",
    );
    expect(zonedToUtc("2026-07-08T09:00", "America/Denver").toISOString()).toBe(
      "2026-07-08T15:00:00.000Z",
    );
  });

  it("handles both daylight-saving changes", () => {
    // 2027-03-14: Chicago skips 02:00-03:00; 02:30 doesn't exist and lands at 03:30 CDT.
    expect(zonedToUtc("2027-03-14T02:30", "America/Chicago").toISOString()).toBe(
      "2027-03-14T08:30:00.000Z",
    );
    expect(zonedToUtc("2027-03-14T03:30", "America/Chicago").toISOString()).toBe(
      "2027-03-14T08:30:00.000Z",
    );
    // 2026-11-01: 01:30 happens twice; the first (CDT) is used.
    expect(zonedToUtc("2026-11-01T01:30", "America/Chicago").toISOString()).toBe(
      "2026-11-01T06:30:00.000Z",
    );
  });

  it("round-trips with utcToZoned", () => {
    const instant = new Date("2026-12-08T22:45:00Z");
    expect(utcToZoned(instant, "America/Los_Angeles")).toBe("2026-12-08T14:45");
    expect(zonedToUtc(utcToZoned(instant, "America/Phoenix"), "America/Phoenix")).toEqual(instant);
  });
});

it("shows a moment in the local time of the place", () => {
  expect(formatLocal("2026-12-08T22:45:00Z", "America/Denver")).toBe("Tue, 3:45 PM MST");
});

it("formats durations in hours and minutes", () => {
  expect(formatDuration(55_200)).toBe("15 h 20 min");
  expect(formatDuration(1_500)).toBe("25 min");
  expect(formatDuration(57_600)).toBe("16 h");
});
