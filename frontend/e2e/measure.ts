/** Measurements for perf.e2e.ts. The page-side functions run in the browser. */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const DIST = fileURLToPath(new URL("../dist/", import.meta.url));

/** The gzipped size of the JS the page loads before anything is lazy: the module
 * scripts and preloads named in the built index.html. */
export function initialJsGzipKb(): number {
  const html = readFileSync(`${DIST}index.html`, "utf8");
  const files = [...html.matchAll(/(?:src|href)="\/(assets\/[^"]+\.js)"/g)].map((m) => m[1]);
  const bytes = files.reduce((sum, file) => sum + gzipSync(readFileSync(DIST + file)).length, 0);
  return Math.round(bytes / 102.4) / 10;
}

export interface Sweep {
  frames: number[];
  mutations: number;
  longTasks: number;
}

/** In the page: move the slider one hour per frame, 0 → 48 → 0, ``sweeps`` times, and
 * record each frame's length, long tasks and any change to the trip panel's DOM. */
export function sweepSlider(sweeps: number): Promise<Sweep> {
  const slider = document.querySelector<HTMLInputElement>('input[aria-label="Forecast hour"]');
  const panel = document.getElementById("trip-panel");
  const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  if (!slider || !panel || !setValue) throw new Error("No slider or panel");
  const up = Array.from({ length: 49 }, (_, hour) => hour);
  const down = [...up].reverse();
  const hours = Array.from({ length: sweeps }, () => [...up.slice(1), ...down.slice(1)]).flat();
  let mutations = 0;
  const observer = new MutationObserver((records) => (mutations += records.length));
  observer.observe(panel, {
    subtree: true,
    childList: true,
    attributes: true,
    characterData: true,
  });
  let longTasks = 0;
  const tasks = new PerformanceObserver((list) => (longTasks += list.getEntries().length));
  tasks.observe({ type: "longtask" });
  const frames: number[] = [];
  return new Promise((resolve) => {
    let last = performance.now();
    let index = 0;
    requestAnimationFrame(function step(now) {
      if (index > 0) frames.push(now - last);
      last = now;
      const hour = hours[index++];
      if (hour === undefined) {
        observer.disconnect();
        tasks.disconnect();
        return resolve({ frames, mutations, longTasks });
      }
      setValue.call(slider, String(hour));
      slider.dispatchEvent(new Event("input", { bubbles: true }));
      requestAnimationFrame(step);
    });
  });
}

/** In the page: start collecting Event Timing entries for user interactions. */
export function watchInteractions() {
  const durations: number[] = [];
  (window as unknown as { interactions: number[] }).interactions = durations;
  new PerformanceObserver((list) => {
    // TypeScript's DOM types don't know interactionId yet.
    for (const entry of list.getEntries() as (PerformanceEventTiming & {
      interactionId?: number;
    })[]) {
      if (entry.interactionId) durations.push(entry.duration);
    }
  }).observe({ type: "event", durationThreshold: 16, buffered: true } as PerformanceObserverInit);
}

/** In the page: the slowest interaction so far, the INP of a short visit. */
export const slowestInteraction = () =>
  Math.max(0, ...(window as unknown as { interactions: number[] }).interactions);

/** In the page: the GPU the browser draws with. */
export function renderer(): string {
  const gl = document.createElement("canvas").getContext("webgl");
  const info = gl?.getExtension("WEBGL_debug_renderer_info");
  return gl && info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : "unknown";
}

/** In the page: for each plan so far, the "route-paint" measure, and the same from the
 * plan response's last byte, so the time React spends drawing the panel counts too. */
export function routePaints() {
  const plans = performance
    .getEntriesByType("resource")
    .filter((entry) => entry.name.endsWith("/api/plan/prepare")) as PerformanceResourceTiming[];
  return performance.getEntriesByName("route-paint").map((paint, index) => ({
    routePaintMs: paint.duration,
    responseToRoutePaintMs: paint.startTime + paint.duration - (plans[index]?.responseEnd ?? NaN),
  }));
}
