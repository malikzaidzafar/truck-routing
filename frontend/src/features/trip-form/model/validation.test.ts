import { describe, expect, it } from "vitest";

import { FRESH_VALUES } from "./driverHours";
import { type TripValues, validate } from "./validation";

const NOW = new Date("2026-12-08T12:00:00Z");
const CHICAGO = { label: "Chicago, IL", lat: 41.88, lon: -87.62, timezone: "America/Chicago" };
const DENVER = { label: "Denver, CO", lat: 39.74, lon: -104.98, timezone: "America/Denver" };
const VALID: TripValues = {
  origin: CHICAGO,
  destination: DENVER,
  departure: "2026-12-08T09:00",
  cargoLb: "42000",
  intervalMi: 25,
  driver: FRESH_VALUES,
  scenario: null,
};

it("builds the API request, reading the departure in the origin's time zone", () => {
  expect(validate(VALID, NOW)).toEqual({
    errors: {},
    request: {
      origin: { label: "Chicago, IL", lat: 41.88, lon: -87.62 },
      destination: { label: "Denver, CO", lat: 39.74, lon: -104.98 },
      departure: "2026-12-08T15:00:00.000Z",
      cargo_lb: 42000,
      interval_mi: 25,
    },
  });
});

describe("refuses", () => {
  const errorsFor = (change: Partial<TripValues>) => validate({ ...VALID, ...change }, NOW).errors;

  it("places that weren't picked from the list", () => {
    expect(errorsFor({ origin: null, destination: null })).toMatchObject({
      origin: "Pick a starting town from the list.",
      destination: "Pick a destination town from the list.",
    });
  });

  it("the same place twice", () => {
    expect(errorsFor({ destination: CHICAGO }).destination).toBe(
      "Pick a destination other than the start.",
    );
  });

  it("a departure in the past or more than 5 days out", () => {
    expect(errorsFor({ departure: "2026-12-08T05:30" }).departure).toBe(
      "Pick a departure that isn't in the past.",
    );
    expect(errorsFor({ departure: "2026-12-13T07:00" }).departure).toBe(
      "Pick a departure within 5 days.",
    );
    expect(errorsFor({ departure: "" }).departure).toBe("Enter a departure date and time.");
  });

  it("a load outside 0 to 50,000 lb", () => {
    for (const cargoLb of ["", "-1", "50001", "heavy"]) {
      expect(errorsFor({ cargoLb }).cargoLb).toBe("Enter a load from 0 to 50,000 lb.");
    }
    expect(errorsFor({ cargoLb: "50000" }).cargoLb).toBeUndefined();
  });
});
