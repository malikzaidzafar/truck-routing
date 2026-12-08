import { expect, it } from "vitest";

import type { Route } from "../../../api/types";
import { riskRuns } from "./riskRuns";

const route = (levels: (number | null)[]) =>
  ({
    length_mi: 100,
    checkpoints: levels.map((level, i) => ({ mile: Math.min(i * 25, 100), level })),
  }) as unknown as Route;

it("merges neighbouring checkpoints of one level and tiles the route", () => {
  expect(riskRuns(route([0, 0, 3, 3, 0]))).toEqual([
    { key: "low", from: 0, to: 37.5 },
    { key: "severe", from: 37.5, to: 87.5 },
    { key: "low", from: 87.5, to: 100 },
  ]);
});

it("keeps Unknown apart from Low", () => {
  expect(riskRuns(route([0, null, null, 0, 0])).map((run) => run.key)).toEqual([
    "low",
    "unknown",
    "low",
  ]);
});
