import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { App } from "./App";

// MapLibre needs WebGL, which jsdom lacks; the map has its own checks in the browser.
vi.mock("../features/map/components/MapView", () => ({ MapView: () => null }));

function renderApp() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

it("pings the API on load and shows when the server is ready", async () => {
  const fetchMock = vi.fn().mockResolvedValue(Response.json({ status: "ok", cache: "ok" }));
  vi.stubGlobal("fetch", fetchMock);
  renderApp();
  expect(screen.getByRole("status")).toHaveTextContent("Waking the server");
  expect(await screen.findByText("Server ready")).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith("/api/health", expect.anything());
});

it("says so when the server can't be reached", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 503 })));
  renderApp();
  expect(await screen.findByText("Server unreachable")).toBeInTheDocument();
});

it("lays out the trip panel, the map with its legend, and the time dock", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "ok" })));
  renderApp();
  expect(
    screen.getByRole("heading", { level: 1, name: "Weather-aware truck routing" }),
  ).toBeVisible();
  expect(screen.getByRole("main", { name: "Map" })).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "Weather by hour" })).toBeInTheDocument();
  const legend = screen.getByText("Risk key").closest("details");
  expect(legend).toHaveTextContent("Risk keyLowModerateHighSevereNo TravelUnknown");
  await screen.findByText("Server ready");
});
