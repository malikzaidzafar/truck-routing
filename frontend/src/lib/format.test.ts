import { expect, it } from "vitest";

import type { Checkpoint } from "../api/types";
import { causeText, checkpointNotes, conditionsText } from "./format";

const WIND_RULE = { wind_from_mph: 35, wind_below_mph: 45, load_over_lb: 40_000, level: 3 };

function checkpoint(level: number | null, advisories: string[] = []): Checkpoint {
  return {
    level,
    causes: [{ condition: "wind", value: 41.4, level: 3, load_rule: WIND_RULE }],
    advisories,
  } as unknown as Checkpoint;
}

it("names the load rule when it raised the level", () => {
  expect(causeText({ condition: "wind", value: 41.4, level: 3, load_rule: WIND_RULE })).toBe(
    "Wind 41 mph with a load over 40,000 lb",
  );
  expect(causeText({ condition: "rain", value: 1, level: 3, load_rule: null })).toBe(
    "Rain 1.00 in/hr",
  );
});

it("lists causes only above Low, and advisories always", () => {
  expect(checkpointNotes(checkpoint(3, ["gusts"]))).toEqual([
    "Wind 41 mph with a load over 40,000 lb",
    "Strong gusts",
  ]);
  expect(checkpointNotes(checkpoint(0, ["low_confidence"]))).toEqual([
    "Forecast more than 36 hours ahead: less certain",
  ]);
});

it("spells out missing weather instead of showing zero", () => {
  const text = conditionsText({
    wind_mph: null,
    gust_mph: 30.4,
    wind_direction_deg: null,
    rain_in_hr: 0,
    snow_in_hr: null,
    temperature_f: 28,
  });
  expect(text).toEqual({
    wind: "No data",
    gust: "30 mph",
    rain: "0.00 in/hr",
    snow: "No data",
    temperature: "28 °F",
  });
});
