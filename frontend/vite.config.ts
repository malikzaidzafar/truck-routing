import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const API_PROXY = { "/api": "http://localhost:8000" };

export default defineConfig({
  plugins: [react()],
  server: {
    // In production Vercel rewrites /api to the API; locally Vite does the same.
    proxy: API_PROXY,
  },
  // The production build, served locally for the end-to-end, performance and Lighthouse runs.
  preview: { proxy: API_PROXY },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test-setup.ts"],
  },
});
