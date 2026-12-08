import { expect, it } from "vitest";

import type { Plan, Route } from "../../../api/types";
import { mileAt, pointAtMile, truckPoints } from "./trucks";

const DEPARTURE = "2026-12-08T12:00:00Z";
const ROUTE = {
  id: "A",
  length_mi: 100,
  arrival: "2026-12-08T14:00:00Z",
  // A straight north-south line; its own length is ~69 mi, stretched onto the route's 100.
  geometry: [
    [40, -100],
    [41, -100],
  ],
  checkpoints: [
    { mile: 0, eta: DEPARTURE },
    { mile: 50, eta: "2026-12-08T13:30:00Z" },
  ],
  stops: [],
} as unknown as Route;

const at = (iso: string) => mileAt(ROUTE, DEPARTURE, Date.parse(iso));

it("moves the truck by its checkpoint arrival times", () => {
  expect(at("2026-12-08T11:00:00Z")).toBe(0);
  expect(at("2026-12-08T12:45:00Z")).toBe(25);
  expect(at("2026-12-08T13:45:00Z")).toBe(75);
  expect(at("2026-12-08T18:00:00Z")).toBe(100);
});

it("parks the truck through a stop", () => {
  const route = {
    ...ROUTE,
    arrival: "2026-12-08T15:00:00Z",
    stops: [{ mile: 60, start: "2026-12-08T13:42:00Z", end: "2026-12-08T14:12:00Z" }],
  } as unknown as Route;
  const mile = (iso: string) => mileAt(route, DEPARTURE, Date.parse(iso));
  expect(mile("2026-12-08T13:42:00Z")).toBe(60);
  expect(mile("2026-12-08T14:00:00Z")).toBe(60);
  expect(mile("2026-12-08T14:36:00Z")).toBe(80);
});

it("places a route mile on the drawn line", () => {
  const [lat, lon] = pointAtMile(ROUTE, 50);
  expect(lat).toBeCloseTo(40.5, 6);
  expect(lon).toBe(-100);
});

it("gives one truck per route, marking the shown one", () => {
  const plan = { trip: { departure: DEPARTURE }, routes: [ROUTE] } as unknown as Plan;
  const trucks = truckPoints(plan, Date.parse("2026-12-08T14:00:00Z"), "A");
  expect(trucks.features[0]?.geometry.coordinates).toEqual([-100, 41]);
  expect(trucks.features[0]?.properties).toEqual({ routeId: "A", shown: true });
});
