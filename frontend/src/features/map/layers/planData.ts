/** A plan as GeoJSON for the map: the shown route split into runs by risk, the other
 * routes plain, the shown route's checkpoints and rests, and a shield per route. */
import type { Feature, FeatureCollection, LineString, Point } from "geojson";

import type { Plan, Route } from "../../../api/types";
import { RISK_ORDER, type RiskKey, riskKey } from "../../../design/riskTokens";
import { cumulativeMiles } from "../../../lib/geo";

export type LineKey = RiskKey | "other";

export interface PlanData {
  routes: FeatureCollection<LineString, { routeId: string; key: LineKey }>;
  checkpoints: FeatureCollection<
    Point,
    { routeId: string; index: number; key: RiskKey; rank: number }
  >;
  shields: FeatureCollection<Point, { routeId: string; recommended: boolean }>;
  rests: FeatureCollection<Point, { routeId: string; mile: number }>;
}

const PARKED = new Set(["rest_10", "restart_34"]);

/** Where along each route its shield sits, by ranking position, so shields don't stack
 * where routes share a road. */
const SHIELD_AT = [0.5, 0.36, 0.64];

const lonLat = ([lat = 0, lon = 0]: number[]) => [lon, lat];
const collection = <G extends LineString | Point, P>(features: Feature<G, P>[]) => ({
  type: "FeatureCollection" as const,
  features,
});
const line = (points: number[][]) => ({
  type: "LineString" as const,
  coordinates: points.map(lonLat),
});
const point = (p: number[]) => ({ type: "Point" as const, coordinates: lonLat(p) });

/** The route's line in runs of one risk level, each segment taking the level of the
 * checkpoint nearest its middle (checkpoints cover the miles around them). */
export function riskRuns(route: Route): { key: RiskKey; points: number[][] }[] {
  const geometry = route.geometry;
  const along = cumulativeMiles(geometry);
  // The display geometry is simplified; stretch its miles onto the route's.
  const scale = route.length_mi / (along[along.length - 1] || 1);
  const checkpoints = route.checkpoints;
  const runs: { key: RiskKey; points: number[][] }[] = [];
  let nearest = 0;
  for (let i = 0; i + 1 < geometry.length; i++) {
    const mid = (((along[i] ?? 0) + (along[i + 1] ?? 0)) / 2) * scale;
    while (
      nearest + 1 < checkpoints.length &&
      Math.abs((checkpoints[nearest + 1]?.mile ?? 0) - mid) <=
        Math.abs((checkpoints[nearest]?.mile ?? 0) - mid)
    ) {
      nearest++;
    }
    const key = riskKey(checkpoints[nearest]?.level ?? null);
    const last = runs[runs.length - 1];
    if (last?.key === key) last.points.push(geometry[i + 1] ?? []);
    else runs.push({ key, points: [geometry[i] ?? [], geometry[i + 1] ?? []] });
  }
  return runs;
}

function pointAt(geometry: number[][], fraction: number): number[] {
  const along = cumulativeMiles(geometry);
  const target = (along[along.length - 1] ?? 0) * fraction;
  const index = along.findIndex((miles) => miles >= target);
  return geometry[Math.max(index, 0)] ?? [];
}

export function planData(plan: Plan, shownId: string): PlanData {
  const routes = plan.routes.flatMap((route) =>
    route.id === shownId
      ? riskRuns(route).map((run) => ({
          type: "Feature" as const,
          geometry: line(run.points),
          properties: { routeId: route.id, key: run.key as LineKey },
        }))
      : [
          {
            type: "Feature" as const,
            geometry: line(route.geometry),
            properties: { routeId: route.id, key: "other" as LineKey },
          },
        ],
  );
  const shown = plan.routes.find((route) => route.id === shownId);
  const checkpoints = (shown?.checkpoints ?? []).map((checkpoint, index) => {
    const key = riskKey(checkpoint.level);
    return {
      type: "Feature" as const,
      geometry: point(checkpoint.point),
      // Higher risk draws on top; Unknown sits just above Low.
      properties: {
        routeId: shownId,
        index,
        key,
        rank: key === "unknown" ? 0.5 : RISK_ORDER.indexOf(key),
      },
    };
  });
  const shields = plan.ranking.order.flatMap((id, position) => {
    const route = plan.routes.find((r) => r.id === id);
    if (!route) return [];
    return [
      {
        type: "Feature" as const,
        geometry: point(pointAt(route.geometry, SHIELD_AT[position] ?? 0.5)),
        properties: { routeId: id, recommended: id === plan.ranking.recommended },
      },
    ];
  });
  const rests = (shown?.stops ?? [])
    .filter((stop) => PARKED.has(stop.activity))
    .map((stop) => ({
      type: "Feature" as const,
      geometry: point(stop.point),
      properties: { routeId: shownId, mile: stop.mile },
    }));
  return {
    routes: collection(routes),
    checkpoints: collection(checkpoints),
    shields: collection(shields),
    rests: collection(rests),
  };
}

/** [[west, south], [east, north]] around every route. */
export function planBounds(plan: Plan): [[number, number], [number, number]] {
  const points = plan.routes.flatMap((route) => route.geometry);
  const lats = points.map((p) => p[0] ?? 0);
  const lons = points.map((p) => p[1] ?? 0);
  return [
    [Math.min(...lons), Math.min(...lats)],
    [Math.max(...lons), Math.max(...lats)],
  ];
}
