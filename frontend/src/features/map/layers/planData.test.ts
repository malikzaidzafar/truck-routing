import { expect, it } from "vitest";

import type { Plan, Route } from "../../../api/types";
import { planBounds, planData, riskRuns } from "./planData";

// A straight east-west road along the equator: 0.1° of longitude is about 6.9 mi.
const GEOMETRY = [0, 0.1, 0.2, 0.3, 0.4].map((lon) => [0, lon]);

function route(id: string, levels: (number | null)[]): Route {
  return {
    id,
    geometry: GEOMETRY,
    length_mi: 27.6,
    // One checkpoint in the middle of each 6.9 mi segment.
    checkpoints: levels.map((level, i) => ({
      mile: 3.45 + i * 6.9,
      point: [0, 0.05 + i * 0.1],
      level,
    })),
    stops: [
      { activity: "break_30", mile: 5, point: [0, 0.07] },
      { activity: "rest_10", mile: 20, point: [0, 0.29] },
    ],
  } as unknown as Route;
}

it("colours each stretch by the nearest checkpoint and merges equal neighbours", () => {
  const runs = riskRuns(route("A", [0, 3, null, null]));
  expect(runs.map((run) => [run.key, run.points.length])).toEqual([
    ["low", 2],
    ["severe", 2],
    ["unknown", 3],
  ]);
  // Runs share their joining point, so the line has no gaps.
  expect(runs[0]?.points.at(-1)).toEqual(runs[1]?.points[0]);
});

it("draws only the shown route by risk, the others plain, with a shield per route", () => {
  const plan = {
    routes: [route("A", [0, 0, 0, 0]), route("B", [4, 4, 4, 4])],
    ranking: { order: ["A", "B"], recommended: "A" },
  } as unknown as Plan;
  const data = planData(plan, "B");
  expect(data.routes.features.map((f) => [f.properties.routeId, f.properties.key])).toEqual([
    ["A", "other"],
    ["B", "no_travel"],
  ]);
  expect(data.checkpoints.features).toHaveLength(4);
  expect(data.checkpoints.features[0]?.properties).toEqual({
    routeId: "B",
    index: 0,
    key: "no_travel",
    rank: 4,
  });
  expect(data.shields.features.map((f) => f.properties)).toEqual([
    { routeId: "A", recommended: true },
    { routeId: "B", recommended: false },
  ]);
  // Only the shown route's rests are marked; short breaks are not.
  expect(data.rests.features.map((f) => [f.properties, f.geometry.coordinates])).toEqual([
    [{ routeId: "B", mile: 20 }, [0.29, 0]],
  ]);
  expect(planBounds(plan)).toEqual([
    [0, 0],
    [0.4, 0],
  ]);
});
