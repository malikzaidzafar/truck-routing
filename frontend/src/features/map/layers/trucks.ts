/** Where each truck is at a given moment, from its checkpoint arrival times. */
import type { FeatureCollection, Point } from "geojson";

import type { Plan, Route } from "../../../api/types";
import { cumulativeMiles } from "../../../lib/geo";

/** Route mile reached at ``time``: linear between known (time, mile) pairs, parked
 * through each stop, held at the start before departure and at the end after arrival. */
export function mileAt(route: Route, departure: string, time: number): number {
  const known = (
    [
      [Date.parse(departure), 0],
      ...route.checkpoints.map((c): [number, number] => [Date.parse(c.eta), c.mile]),
      ...route.stops.flatMap((stop): [number, number][] => [
        [Date.parse(stop.start), stop.mile],
        [Date.parse(stop.end), stop.mile],
      ]),
      [Date.parse(route.arrival), route.length_mi],
    ] satisfies [number, number][]
  ).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (time <= (known[0]?.[0] ?? 0)) return 0;
  for (let i = 1; i < known.length; i++) {
    const [t1, m1] = known[i] ?? [0, 0];
    const [t0, m0] = known[i - 1] ?? [0, 0];
    if (time <= t1) return t1 === t0 ? m1 : m0 + ((time - t0) / (t1 - t0)) * (m1 - m0);
  }
  return route.length_mi;
}

/** The [lat, lon] at ``mile`` along the route's (simplified) line. */
export function pointAtMile(route: Route, mile: number): number[] {
  const line = route.geometry;
  const along = cumulativeMiles(line);
  const target = (mile / route.length_mi) * (along[along.length - 1] ?? 0);
  for (let i = 1; i < line.length; i++) {
    const end = along[i] ?? 0;
    if (target <= end) {
      const start = along[i - 1] ?? 0;
      const t = end === start ? 0 : (target - start) / (end - start);
      const [lat0 = 0, lon0 = 0] = line[i - 1] ?? [];
      const [lat1 = 0, lon1 = 0] = line[i] ?? [];
      return [lat0 + (lat1 - lat0) * t, lon0 + (lon1 - lon0) * t];
    }
  }
  return line[line.length - 1] ?? [0, 0];
}

export function truckPoints(
  plan: Plan,
  time: number,
  shownId: string,
): FeatureCollection<Point, { routeId: string; shown: boolean }> {
  return {
    type: "FeatureCollection",
    features: plan.routes.map((route) => {
      const [lat = 0, lon = 0] = pointAtMile(route, mileAt(route, plan.trip.departure, time));
      return {
        type: "Feature",
        geometry: { type: "Point", coordinates: [lon, lat] },
        properties: { routeId: route.id, shown: route.id === shownId },
      };
    }),
  };
}
