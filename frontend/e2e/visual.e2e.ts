/** Visual regression at 1440×900, 1024×768 and 390×844 in both themes, and in forced colours.
 *
 * Scenario dates move every day, so these replay one recorded Wyoming wind plan with the
 * browser clock frozen the day before its departure. To record it again, with the API up:
 *   RECORD_HAR=1 npx playwright test visual && npx playwright test visual --update-snapshots
 */
import { existsSync } from "node:fs";

import type { Page } from "@playwright/test";

import { expect, HAR, planScenario, recordedNow, SCENARIOS, test } from "./app";

const RECORD = !!process.env.RECORD_HAR;
const SIZES = [
  [1440, 900],
  [1024, 768],
  [390, 844],
] as const;

async function replay(page: Page) {
  await page.routeFromHAR(HAR, { url: "**/api/**", update: RECORD, updateContent: "embed" });
  if (!RECORD) await page.clock.setFixedTime(recordedNow());
  await page.goto("/");
  expect(await page.evaluate(() => matchMedia("(prefers-reduced-motion: reduce)").matches)).toBe(
    true,
  );
  await expect(page.getByText("Server ready")).toBeAttached();
  await expect(page.getByRole("button", { name: SCENARIOS.wind })).toBeVisible();
}

/** The map has drawn its plan and the heatmap's first frame. */
async function settled(page: Page) {
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  await expect(page.getByText("Getting 48 hours of forecast along the corridor")).toHaveCount(0);
  await page.waitForFunction(() => document.fonts.status === "loaded");
  await page.waitForTimeout(1500);
}

test.use({ reducedMotion: "reduce" });

test("record the Wyoming wind plan", async ({ page }) => {
  test.skip(!RECORD, "Set RECORD_HAR=1 to record the plan these screenshots replay.");
  await replay(page);
  await planScenario(page, SCENARIOS.wind);
  await settled(page);
});

for (const [width, height] of SIZES) {
  for (const colorScheme of ["light", "dark"] as const) {
    test.describe(`${width}×${height} ${colorScheme}`, () => {
      test.skip(RECORD || !existsSync(HAR), "Replays the recorded plan.");
      test.use({ viewport: { width, height }, colorScheme });

      test("empty", async ({ page }) => {
        await replay(page);
        await settled(page);
        await expect(page).toHaveScreenshot(`empty-${width}-${colorScheme}.png`);
      });

      test("planned", async ({ page }) => {
        await replay(page);
        await planScenario(page, SCENARIOS.wind);
        await settled(page);
        await expect(page).toHaveScreenshot(`planned-${width}-${colorScheme}.png`);
      });
    });
  }
}

test("planned in forced colours", async ({ page }) => {
  test.skip(RECORD || !existsSync(HAR), "Replays the recorded plan.");
  await page.emulateMedia({ forcedColors: "active" });
  await replay(page);
  await planScenario(page, SCENARIOS.wind);
  await settled(page);
  await expect(page).toHaveScreenshot("planned-forced-colors.png");
});
