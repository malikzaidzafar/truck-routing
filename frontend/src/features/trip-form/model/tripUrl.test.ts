import { expect, it } from "vitest";

import type { PrepareRequest } from "../../../api/types";
import { FRESH_VALUES } from "./driverHours";
import { tripFromSearch, tripToSearch } from "./tripUrl";
import type { TripValues } from "./validation";

const BASE: TripValues = {
  origin: null,
  destination: null,
  departure: "",
  cargoLb: "",
  intervalMi: 25,
  driver: FRESH_VALUES,
  scenario: null,
};
const TRIP: TripValues = {
  ...BASE,
  origin: { label: "Chicago, IL", lat: 41.87811, lon: -87.6298, timezone: "America/Chicago" },
  destination: { label: "Denver, CO", lat: 39.73915, lon: -104.9847, timezone: "America/Denver" },
  departure: "2026-12-09T07:00",
  cargoLb: "30000",
  intervalMi: 10,
  driver: { drivenH: "3", onDutyH: "", cycleH: "40" },
};
const REQUEST = {
  departure: "2026-12-09T13:00:00.000Z",
  cargo_lb: 30000,
  interval_mi: 10,
} as PrepareRequest;

it("opens a shared link as the trip that made it, in the origin's local time", () => {
  const search = tripToSearch(TRIP, REQUEST);
  expect(search).not.toContain("duty");
  expect(tripFromSearch(`?${search}`, BASE)).toEqual({ values: TRIP });
});

it("keeps only the scenario id, whose departure moves every day", () => {
  const search = tripToSearch({ ...TRIP, scenario: "wyoming-wind" }, REQUEST);
  expect(search).toBe("scenario=wyoming-wind");
  expect(tripFromSearch(search, BASE)).toEqual({ scenario: "wyoming-wind" });
});

it("ignores a link without two readable places", () => {
  expect(tripFromSearch("", BASE)).toBeNull();
  expect(tripFromSearch("from=41,-87,America/Chicago,Chicago&to=x", BASE)).toBeNull();
  expect(tripFromSearch("from=41,-87,Mars/Base,A&to=39,-104,America/Denver,B", BASE)).toBeNull();
  expect(
    tripFromSearch("from=91,-87,America/Chicago,A&to=39,-104,America/Denver,B", BASE),
  ).toBeNull();
  expect(tripFromSearch("from=,,America/Chicago,A&to=39,-104,America/Denver,B", BASE)).toBeNull();
});

it("leaves an unreadable departure or interval for the form to ask about", () => {
  const shared = tripFromSearch(
    "from=41,-87,America/Chicago,Chicago, IL&to=39,-104,America/Denver,Denver&leave=soon&every=7",
    BASE,
  );
  expect(shared).toMatchObject({
    values: { departure: "", intervalMi: 25, cargoLb: "", origin: { label: "Chicago, IL" } },
  });
});
