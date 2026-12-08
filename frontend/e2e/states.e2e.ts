/** Every state the app can be in, at three sizes in both themes: axe finds nothing, nothing
 * scrolls sideways, and a screenshot of each lands in test-results for a look. */
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { expect, planScenario, recordedJson, replayPlan, SCENARIOS, test } from "./app";

const SIZES = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "laptop", width: 1024, height: 768 },
  { name: "drawer", width: 820, height: 1180 },
  { name: "phone", width: 390, height: 844 },
] as const;
const THEMES = ["light", "dark"] as const;

const failWith = (page: Page, status: number, code: string, message: string) =>
  page.route("**/api/plan/prepare", (route) =>
    route.fulfill({ status, json: { error: { code, message, details: {} } } }),
  );

/** The recorded wind plan, with notices edited into it. */
async function planWithNotices(page: Page, notices: string[]) {
  await replayPlan(page);
  await page.route("**/api/plan/prepare", (route) => {
    const body = recordedJson<{ plan: object }>("/api/plan/prepare");
    return route.fulfill({ json: { ...body, plan: { ...body.plan, notices } } });
  });
  await page.goto("/");
  await planScenario(page, SCENARIOS.wind);
}

const STATES: Record<string, (page: Page) => Promise<void>> = {
  empty: async (page) => {
    await page.goto("/");
    await expect(page.getByRole("button", { name: SCENARIOS.wind })).toBeVisible();
  },
  "form errors": async (page) => {
    await page.goto("/");
    await page.getByRole("button", { name: "Plan trip" }).click();
    await expect(page.getByRole("combobox", { name: "To" })).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  },
  suggestions: async (page) => {
    await page.goto("/");
    await page.getByRole("combobox", { name: "From" }).fill("Chic");
    await expect(page.getByRole("option").first()).toBeVisible({ timeout: 15_000 });
  },
  "no suggestions": async (page) => {
    // The search is fuzzy, so no real name is sure to match nothing.
    await page.route("**/api/places/suggest*", (route) => route.fulfill({ json: [] }));
    await page.goto("/");
    await page.getByRole("combobox", { name: "From" }).fill("Zzzzqx");
    await expect(page.getByText("No US town matches that name.")).toBeVisible();
  },
  planning: async (page) => {
    await page.route("**/api/plan/prepare", () => new Promise(() => {}));
    await page.goto("/");
    await page.getByRole("button", { name: SCENARIOS.wind }).click();
    await expect(page.getByText("Finding three truck routes")).toBeVisible();
  },
  "too many trips": async (page) => {
    await failWith(page, 429, "RATE_LIMITED", "Throttled");
    await page.goto("/");
    await page.getByRole("button", { name: SCENARIOS.wind }).click();
    await expect(page.getByRole("alert")).toContainText("Too many trips planned at once");
  },
  "planner unreachable": async (page) => {
    await page.route("**/api/plan/prepare", (route) => route.abort());
    await page.goto("/");
    await page.getByRole("button", { name: SCENARIOS.wind }).click();
    await expect(page.getByRole("alert")).toContainText("The planner couldn't be reached");
  },
  planned: async (page) => {
    await replayPlan(page);
    await page.goto("/");
    await planScenario(page, SCENARIOS.wind);
  },
  "rest stop": async (page) => {
    await page.goto("/");
    await planScenario(page, SCENARIOS.rest);
  },
  "everything blocked": async (page) => {
    await page.goto("/");
    await planScenario(page, SCENARIOS.blocked);
  },
  "fallback notices": async (page) => {
    await planWithNotices(page, ["routing_fallback", "weather_fallback", "over_gross_limit"]);
    const notices = page.getByRole("list", { name: "About this plan" });
    await expect(notices.getByRole("listitem")).toHaveCount(3);
    await expect(notices).toContainText("Truck routing was unavailable");
  },
  "map unavailable": async (page) => {
    await page.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    await replayPlan(page);
    await page.goto("/");
    await expect(page.getByText("The map couldn't load in this browser.")).toBeVisible();
    await planScenario(page, SCENARIOS.wind);
  },
  "heatmap failed": async (page) => {
    await replayPlan(page);
    await page.route("**/api/heatmap/prepare", (route) => route.abort());
    await page.goto("/");
    await planScenario(page, SCENARIOS.wind);
    await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
  },
};

for (const size of SIZES) {
  test.describe(size.name, () => {
    test.use({
      viewport: { width: size.width, height: size.height },
      hasTouch: size.name === "phone",
      isMobile: size.name === "phone",
      reducedMotion: "reduce",
    });
    for (const [name, arrange] of Object.entries(STATES)) {
      test(`${name} in both themes`, async ({ page }, testInfo) => {
        const problems: string[] = [];
        page.on("pageerror", (error) => problems.push(error.message));
        page.on("console", (message) => {
          if (message.type() === "error") problems.push(message.text());
        });
        await arrange(page);
        if (name !== "map unavailable")
          await expect(page.locator(".maplibregl-canvas")).toBeVisible();
        for (const colorScheme of THEMES) {
          await page.emulateMedia({ colorScheme });
          await expect(page.locator("html")).toHaveAttribute("data-theme", colorScheme);
          const { violations } = await new AxeBuilder({ page }).analyze();
          expect(
            violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(" ")}`),
          ).toEqual([]);
          const sideways = await page.evaluate(
            () => document.documentElement.scrollWidth - window.innerWidth,
          );
          expect(sideways, "page scrolls sideways").toBeLessThanOrEqual(0);
          // The blocked basemap and the failed requests some states set up are expected.
          const unexpected = problems.filter(
            (text) => !/^Failed to load resource|tiles\.openfreemap\.org/.test(text),
          );
          // The theme flips right after the plan draws, while the map may still be loading.
          if (name !== "map unavailable") expect(unexpected, "errors in the page").toEqual([]);
          await page.screenshot({
            path: testInfo.outputPath(`${name.replaceAll(" ", "-")}-${colorScheme}.png`),
          });
        }
      });
    }
  });
}
