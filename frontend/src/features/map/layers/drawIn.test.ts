import type { Feature, FeatureCollection, LineString } from "geojson";
import { expect, it } from "vitest";

import { drawIn } from "./drawIn";

const run = (routeId: string, length: number): Feature<LineString, { routeId: string }> => ({
  type: "Feature",
  geometry: { type: "LineString", coordinates: Array.from({ length }, (_, i) => [i, 0]) },
  properties: { routeId },
});
const routes: FeatureCollection<LineString, { routeId: string }> = {
  type: "FeatureCollection",
  // Route A in two risk runs of 4 and 6 vertices; route B in one run of 10.
  features: [run("A", 4), run("A", 6), run("B", 10)],
};
const lengths = (fraction: number) =>
  drawIn(routes, fraction).features.map((f) => [
    f.properties.routeId,
    f.geometry.coordinates.length,
  ]);

it("draws every route the same share of the way, runs in order", () => {
  expect(lengths(0.6)).toEqual([
    ["A", 4],
    ["A", 2],
    ["B", 6],
  ]);
});

it("draws nothing at the start and everything at the end", () => {
  expect(lengths(0)).toEqual([]);
  expect(lengths(1)).toEqual([
    ["A", 4],
    ["A", 6],
    ["B", 10],
  ]);
});

it("leaves out a run with fewer than two vertices to draw", () => {
  expect(lengths(0.45)).toEqual([
    ["A", 4],
    ["B", 5],
  ]);
});
