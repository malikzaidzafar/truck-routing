/** What every end-to-end test shares: no map tiles, and a way to plan a demo scenario. */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test as base } from "@playwright/test";

export const SCENARIOS = {
  wind: "Wyoming wind",
  rest: "Rest stop dodges a storm",
  lake: "Lake-effect snow",
  blocked: "Everything blocked",
} as const;

// Basemap tiles come from a public server: blocking them keeps the runs offline and the
// map the same every time. The plan layers don't need them.
export const test = base.extend({
  page: async ({ page }, provide) => {
    await page.route("https://tiles.openfreemap.org/**", (route) => route.abort());
    await provide(page);
  },
});

export { expect };

/** One recorded Wyoming wind plan, with the API's other answers around it. */
export const HAR = fileURLToPath(new URL("fixtures/wyoming-wind.har", import.meta.url));
const DAY_MS = 24 * 60 * 60 * 1000;

/** The JSON the recording holds for an API path. */
export function recordedJson<T>(path: string): T {
  const har = JSON.parse(readFileSync(HAR, "utf8"));
  const entry = har.log.entries.find((e: { request: { url: string } }) =>
    e.request.url.endsWith(path),
  );
  return JSON.parse(entry.response.content.text);
}

/** The day before the recorded departure: when the recording's "tomorrow" was planned. */
export function recordedNow(): Date {
  const scenarios = recordedJson<{ id: string; departure: string }[]>("/api/scenarios");
  const wind = scenarios.find((s) => s.id === "wyoming-wind");
  return new Date(Date.parse(wind?.departure ?? "") - DAY_MS);
}

/** Answers the API from the recording, on that day, so the wind plan is the same every run
 * and costs the API nothing (it allows 30 new trips an hour per client). */
export async function replayPlan(page: Page) {
  await page.routeFromHAR(HAR, { url: "**/api/**", notFound: "abort" });
  await page.clock.setFixedTime(recordedNow());
}

export async function planScenario(page: Page, title: string) {
  await page.getByRole("button", { name: title }).click();
  await expect(
    page.getByRole("heading", { level: 2, name: /^(Take Route|Don't drive)/ }),
  ).toBeVisible();
}

/** axe finds nothing in the light theme or the dark one. */
export async function expectAccessible(page: Page) {
  for (const colorScheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme });
    await expect(page.locator("html")).toHaveAttribute("data-theme", colorScheme);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(" ")}`)).toEqual([]);
  }
}
