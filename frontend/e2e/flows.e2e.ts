/** The paths around a plan: form errors, the keyboard, shared links and the phone sheet. */
import { expect, expectAccessible, planScenario, SCENARIOS, test } from "./app";

test("an empty trip says what is missing, accessibly", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Plan trip" }).click();
  await expect(page.getByRole("combobox", { name: "From" })).toHaveAccessibleDescription(
    /Pick a starting town from the list\./,
  );
  await expect(page.getByRole("combobox", { name: "To" })).toHaveAttribute("aria-invalid", "true");
  await expectAccessible(page);
});

test("the keyboard picks a route, steps the hours and plays", async ({ page }) => {
  await page.goto("/");
  await planScenario(page, SCENARIOS.wind);
  await page.keyboard.press("b");
  await expect(page.getByRole("button", { name: "Show route B" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  for (const key of ["]", "]", "]", "["]) await page.keyboard.press(key);
  await expect(page.getByRole("slider", { name: "Forecast hour" })).toHaveValue("2");
  await page.keyboard.press("p");
  await expect(page.getByRole("button", { name: "Pause" })).toBeVisible();
});

test("a copied link plans the same trip in a new window", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  await planScenario(page, SCENARIOS.rest);
  await expect(page).toHaveURL(/\?scenario=rest-dodges-storm$/);
  await page.getByRole("button", { name: "Copy link" }).click();
  await expect(page.getByText("Link copied.")).toBeVisible();
  const link = await page.evaluate(() => navigator.clipboard.readText());
  const opened = await context.newPage();
  await opened.goto(link);
  await expect(opened.getByRole("heading", { name: "Take Route A" })).toBeVisible();
});

test.describe("on a phone", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test("the trip panel is a bottom sheet over the map", async ({ page }) => {
    await page.goto("/");
    const panel = page.locator("#trip-panel");
    // Open far enough to fill in the form.
    await expect(panel).toHaveAttribute("data-snap", "half");
    await page.getByRole("button", { name: "Expand the trip panel" }).focus();
    await page.keyboard.press("ArrowUp");
    await expect(panel).toHaveAttribute("data-snap", "full");
    await page.getByRole("button", { name: "Shrink the trip panel" }).tap();
    await expect(panel).toHaveAttribute("data-snap", "peek");
    await page.getByRole("button", { name: "Expand the trip panel" }).tap();
    await planScenario(page, SCENARIOS.wind);
    // Planned: down to the verdict, so the map shows. Changing the trip opens it again.
    await expect(panel).toHaveAttribute("data-snap", "peek");
    await expect(page.getByRole("slider", { name: "Forecast hour" })).toBeVisible();
    await page.getByRole("button", { name: "Change trip" }).tap();
    await expect(panel).toHaveAttribute("data-snap", "half");
    await expectAccessible(page);
  });
});

test.describe("in a drawer", () => {
  test.use({ viewport: { width: 820, height: 1180 } });

  test("the trip panel is open for the form and the verdict, and closes for the map", async ({
    page,
  }) => {
    await page.goto("/");
    const panel = page.locator("#trip-panel");
    await expect(panel).toHaveAttribute("data-open", "true");
    await expect(page.getByRole("combobox", { name: "From" })).toBeVisible();
    await expect(page.getByRole("combobox", { name: "From" })).not.toBeFocused();
    // The verdict shows in the drawer; closing it gives the map the whole screen.
    await planScenario(page, SCENARIOS.wind);
    await expect(panel).toHaveAttribute("data-open", "true");
    await page.getByRole("button", { name: "Close", exact: true }).click();
    await expect(panel).toHaveAttribute("data-open", "false");
    await expect(page.getByRole("button", { name: "Trip", exact: true })).toBeFocused();
    await page.getByRole("button", { name: "Trip", exact: true }).click();
    await expect(page.getByRole("button", { name: "Close", exact: true })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(panel).toHaveAttribute("data-open", "false");
    await expectAccessible(page);
  });
});

test("changing the theme with a plan on the map keeps the map", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await planScenario(page, SCENARIOS.wind);
  await expect(page.getByText("Getting 48 hours of forecast along the corridor")).toHaveCount(0);
  const toggle = page.getByRole("button", { name: "Dark theme" });
  for (let i = 0; i < 3; i++) await toggle.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("The map couldn't load in this browser.")).toHaveCount(0);
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  expect(errors).toEqual([]);
});
