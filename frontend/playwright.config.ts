import { defineConfig } from "@playwright/test";

const APP = "http://localhost:4173";

// End-to-end runs against the production build and the real API. The demo scenarios
// need no keys and no network, so every story here is the same on every run.
export default defineConfig({
  testDir: "e2e",
  // Not *.spec.ts, which Vitest would pick up as unit tests.
  testMatch: "*.e2e.ts",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  expect: { toHaveScreenshot: { maxDiffPixels: 0 } },
  snapshotPathTemplate: "{testDir}/{testFilePath}-snapshots/{arg}-{platform}{ext}",
  use: {
    baseURL: APP,
    // The installed Chrome, so no browser download; SwiftShader gives MapLibre WebGL headless.
    channel: "chrome",
    launchOptions: { args: ["--enable-unsafe-swiftshader"] },
    viewport: { width: 1440, height: 900 },
    // The form reads times in the browser's zone until a place is picked: pin it.
    timezoneId: "America/Chicago",
    locale: "en-US",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "e2e", testIgnore: "perf.e2e.ts" },
    // Frame times need a real GPU and a quiet machine, so the budgets run on their own.
    { name: "perf", testMatch: "perf.e2e.ts" },
  ],
  webServer: [
    {
      command: "DJANGO_DEBUG=1 uv run python manage.py runserver 8000 --noreload",
      cwd: "../backend",
      url: "http://localhost:8000/api/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: "npm run build && npx vite preview --port 4173 --strictPort",
      url: APP,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
