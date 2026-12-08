import { describe, expect, it } from "vitest";

import type { Heatmap } from "../../../api/types";
import { riskColor } from "../../../design/heatmapRamps";
import { gridOf, imageCorners, renderFrame, valuesAt } from "./heatmap";

// Three points on a 0.25° grid: two side by side and one diagonal, leaving a gap.
const POINTS = [
  [40, -100],
  [40, -99.75],
  [40.25, -99.75],
];

it("recovers the grid the API built, with a hole where no point is", () => {
  const grid = gridOf(POINTS);
  expect([grid.spacing, grid.rows, grid.cols]).toEqual([0.25, 2, 2]);
  expect([...grid.cells]).toEqual([0, 1, -1, 2]);
  expect(imageCorners(grid)).toEqual([
    [-100.125, 40.375],
    [-99.625, 40.375],
    [-99.625, 39.875],
    [-100.125, 39.875],
  ]);
});

it("reads one hour of an hour-major array in natural units", () => {
  const heatmap = {
    points: POINTS,
    rain_hundredths_in: [0, 5, -1, 25, 50, 100],
  } as unknown as Heatmap;
  expect(valuesAt(heatmap, "rain_hundredths_in", 0)).toEqual([0, 0.05, -1]);
  expect(valuesAt(heatmap, "rain_hundredths_in", 1)).toEqual([0.25, 0.5, 1]);
});

describe("renderFrame", () => {
  const grid = gridOf(POINTS);
  const pixel = (frame: ReturnType<typeof renderFrame>, x: number, y: number) => [
    ...frame.data.slice((y * frame.width + x) * 4, (y * frame.width + x) * 4 + 4),
  ];

  it("leaves Low clear and colours higher levels in the risk ramp", () => {
    const colors = [0, 3, 3].map((level) => riskColor(level, "light"));
    const frame = renderFrame(grid, colors);
    expect([frame.width, frame.height]).toEqual([8, 8]);
    // South-west corner is the Low point: fully clear.
    expect(pixel(frame, 0, 7)).toEqual([0, 0, 0, 0]);
    // Toward the Severe points the colour is Severe's (#b3202c), fading at the corridor edge
    // and never stronger than Severe's own alpha (0.62 → 158).
    expect(pixel(frame, 7, 0).slice(0, 3)).toEqual([179, 32, 44]);
    const alphas = Array.from(
      { length: frame.width * frame.height },
      (_, i) => frame.data[i * 4 + 3] ?? 0,
    );
    expect(Math.max(...alphas)).toBeLessThanOrEqual(158);
    expect(Math.max(...alphas)).toBeGreaterThan(100);
    // The hole (north-west) stays clear at its far corner.
    expect(pixel(frame, 0, 0)[3]).toBe(0);
  });

  it("shows Unknown, never as clear Low", () => {
    const frame = renderFrame(
      grid,
      [-1, -1, -1].map((level) => riskColor(level, "light")),
    );
    expect(pixel(frame, 7, 0)[3]).toBeGreaterThan(0);
  });
});
