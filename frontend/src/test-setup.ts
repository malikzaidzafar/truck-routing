import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
  // Planning writes the trip into the address; the next test opens a clean page.
  window.history.replaceState(null, "", "/");
});

// jsdom has no matchMedia; tests run at desktop width in the light theme.
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: (query: string) => ({
    matches: query.includes("min-width"),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }),
});
