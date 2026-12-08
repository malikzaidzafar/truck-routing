/** Each demo scenario tells its story end to end, against the real API, with no a11y faults. */
import { expect, expectAccessible, planScenario, SCENARIOS, test } from "./app";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("the empty page is accessible", async ({ page }) => {
  await expect(page.getByText("Server ready")).toBeAttached();
  await expectAccessible(page);
});

test("Wyoming wind: the load rule sends the truck north on Route C", async ({ page }) => {
  await planScenario(page, SCENARIOS.wind);
  await expect(page.getByRole("heading", { name: "Take Route C" })).toBeVisible();
  await expect(page.getByText("No Severe or High miles on the way.")).toBeVisible();
  await expect(page.getByRole("note")).toContainText("Simulated weather.");
  await expect(page.getByText(/Fewer Severe miles than Route A/)).toBeVisible();
  await expectAccessible(page);
});

test("Rest stop dodges a storm: Route A rests longer and misses it", async ({ page }) => {
  await planScenario(page, SCENARIOS.rest);
  await expect(page.getByRole("heading", { name: "Take Route A" })).toBeVisible();
  await expect(
    page.getByText(/longer than driving to the limit\. Avoids .* Severe miles/),
  ).toBeVisible();
  await expectAccessible(page);
});

test("Lake-effect snow: the inland Route C has the fewest Severe miles", async ({ page }) => {
  await planScenario(page, SCENARIOS.lake);
  await expect(page.getByRole("heading", { name: "Take Route C" })).toBeVisible();
  await expect(page.getByText(/^The least risky route, but it still has/)).toBeVisible();
  await expectAccessible(page);
});

test("Everything blocked: no route now, and a later departure that works", async ({ page }) => {
  await planScenario(page, SCENARIOS.blocked);
  await expect(
    page.getByRole("heading", { name: "Don't drive this trip at this time" }),
  ).toBeVisible();
  await expect(
    page.getByText(/^Route A has no No Travel miles if you leave 5 h later/),
  ).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Plan this departure" }).click();
  await expect(page.getByRole("heading", { name: "Take Route A" })).toBeVisible();
});
