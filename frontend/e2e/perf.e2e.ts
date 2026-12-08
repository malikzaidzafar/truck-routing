/** The ARCHITECTURE.md §4.3 budgets measured in a real browser, written to
 * perf-report.json. Run it alone, on a quiet machine with a GPU: `npm run perf`. */
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { expect, SCENARIOS, test } from "./app";
import {
  initialJsGzipKb,
  renderer,
  routePaints,
  slowestInteraction,
  sweepSlider,
  watchInteractions,
} from "./measure";

const REPORT = fileURLToPath(new URL("../perf-report.json", import.meta.url));
const SWEEPS = 3;
const BUDGETS = {
  initialJsGzipKb: 180,
  averageFps: 60,
  p95FrameMs: 20,
  networkRequests: 0,
  panelMutations: 0,
  routePaintMs: 150,
  responseToRoutePaintMs: 200,
  heatmapFrameMs: 300,
  slowestInteractionMs: 100,
};

// Frame times mean nothing on SwiftShader's software WebGL: draw with the machine's GPU.
test.use({ launchOptions: { args: ["--use-angle=gl", "--ignore-gpu-blocklist"] } });

const percentile = (values: number[], p: number) =>
  [...values].sort((a, b) => a - b)[Math.min(values.length - 1, Math.floor(values.length * p))] ??
  0;
const round = (n: number | null) => (n === null ? null : Math.round(n * 10) / 10);

test("a plan paints fast and the slider sweeps 48 hours at 60 fps", async ({ page }) => {
  await page.addInitScript(watchInteractions);
  await page.goto("/");
  // A driver plans once the page is up: let the lazy map load first.
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  await page.waitForTimeout(1500);
  // Wait on the measure itself: a locator polling the DOM would compete with the paint.
  await page.getByRole("button", { name: SCENARIOS.wind }).click();
  await page.waitForFunction(() => performance.getEntriesByName("route-paint").length > 0);
  await expect(page.getByRole("heading", { name: "Take Route C" })).toBeVisible();
  await expect(page.getByText("Getting 48 hours of forecast along the corridor")).toHaveCount(0);
  await page.waitForTimeout(1500); // the draw-in and the heatmap's idle-time frames

  const heatmapFrameMs = await page.evaluate(
    () => performance.getEntriesByName("heatmap-frame")[0]?.duration ?? null,
  );

  // A second trip on the same page, the way a driver changes plans.
  await page.getByRole("button", { name: "Change trip" }).click();
  await page.getByRole("button", { name: SCENARIOS.rest }).click();
  await page.waitForFunction(() => performance.getEntriesByName("route-paint").length > 1);
  await expect(page.getByRole("heading", { name: "Take Route A" })).toBeVisible();
  await page.waitForTimeout(1500);
  const plans = await page.evaluate(routePaints);

  const requests: string[] = [];
  page.on("request", (request) => requests.push(request.url()));
  const sweep = await page.evaluate(sweepSlider, SWEEPS);
  page.removeAllListeners("request");

  // A few ordinary interactions for the INP stand-in.
  await page.getByRole("button", { name: "Show route B" }).click();
  await page.getByRole("slider", { name: "Forecast hour" }).focus();
  for (let i = 0; i < 3; i++) await page.keyboard.press("ArrowRight");
  await page.getByRole("radio", { name: "Wind" }).click();
  await page.getByRole("radio", { name: "Risk" }).click();
  await page.waitForTimeout(500);

  const mean = sweep.frames.reduce((sum, ms) => sum + ms, 0) / sweep.frames.length;
  const browser = page.context().browser();
  const measured = {
    initialJsGzipKb: initialJsGzipKb(),
    averageFps: round(1000 / mean) ?? 0,
    p95FrameMs: round(percentile(sweep.frames, 0.95)) ?? Infinity,
    networkRequests: requests.length,
    panelMutations: sweep.mutations,
    // The slower of the two plans.
    routePaintMs: round(Math.max(...plans.map((plan) => plan.routePaintMs))) ?? Infinity,
    responseToRoutePaintMs:
      round(Math.max(...plans.map((plan) => plan.responseToRoutePaintMs))) ?? Infinity,
    heatmapFrameMs: round(heatmapFrameMs) ?? Infinity,
    slowestInteractionMs: await page.evaluate(slowestInteraction),
  };
  const report = {
    measuredAt: new Date().toISOString(),
    browser: `${browser?.browserType().name()} ${browser?.version()}`,
    renderer: await page.evaluate(renderer),
    scenario: "wyoming-wind",
    sliderSteps: sweep.frames.length,
    worstFrameMs: round(Math.max(...sweep.frames)),
    longTasksDuringSweep: sweep.longTasks,
    routePaints: plans.map((plan) => ({
      routePaintMs: round(plan.routePaintMs),
      responseToRoutePaintMs: round(plan.responseToRoutePaintMs),
    })),
    measured,
    budgets: BUDGETS,
  };
  writeFileSync(REPORT, `${JSON.stringify(report, null, 2)}\n`);

  expect(requests, "requests while scrubbing").toEqual([]);
  expect(measured.panelMutations).toBe(0);
  expect(measured.initialJsGzipKb).toBeLessThanOrEqual(BUDGETS.initialJsGzipKb);
  // rAF lands a hair either side of 16.7 ms, so 60 fps reads as 59.x on a perfect run.
  expect(measured.averageFps).toBeGreaterThanOrEqual(BUDGETS.averageFps - 1);
  expect(measured.p95FrameMs).toBeLessThan(BUDGETS.p95FrameMs);
  expect(measured.routePaintMs).toBeLessThan(BUDGETS.routePaintMs);
  expect(measured.responseToRoutePaintMs).toBeLessThan(BUDGETS.responseToRoutePaintMs);
  expect(measured.heatmapFrameMs).toBeLessThan(BUDGETS.heatmapFrameMs);
  expect(measured.slowestInteractionMs).toBeLessThan(BUDGETS.slowestInteractionMs);
});
