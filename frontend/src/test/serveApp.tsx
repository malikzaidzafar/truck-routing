import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { vi } from "vitest";

import { App } from "../app/App";
import { PLAN, PREPARED } from "./fixtures";

export const SCENARIO = {
  id: "wyoming-wind",
  title: "Wyoming wind",
  description: "A day of 40 mph winds on I-80.",
  origin: { label: "Salt Lake City, UT", lat: 40.76, lon: -111.89, timezone: "America/Denver" },
  destination: { label: "Omaha, NE", lat: 41.26, lon: -95.93, timezone: "America/Chicago" },
  departure: new Date(Math.ceil(Date.now() / 3_600_000) * 3_600_000 + 86_400_000).toISOString(),
  cargo_lb: 42000,
  interval_mi: 25,
};

/** The whole app on a stubbed fetch: the API answers with the fixtures, Open-Meteo with
 * ``openMeteo``. ``bodyOf(url)`` is the JSON body first sent to that URL. */
export function serveApp(openMeteo: () => Response, prepared: unknown = PREPARED) {
  const fetchMock = vi.fn(async (url: string) => {
    if (url.startsWith("https://api.open-meteo.com")) return openMeteo();
    if (url === "/api/plan/prepare") return Response.json(prepared);
    if (url === "/api/scenarios") return Response.json([SCENARIO]);
    if (url === "/api/plan/evaluate") return Response.json(PLAN);
    if (url.startsWith("/api/places/suggest")) {
      return Response.json([
        { label: "Denver, CO", lat: 39.74, lon: -104.98, timezone: "America/Denver" },
      ]);
    }
    return Response.json({ status: "ok", cache: "ok" });
  });
  vi.stubGlobal("fetch", fetchMock);
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>,
  );
  const bodyOf = (url: string) => {
    const call = fetchMock.mock.calls.find(([called]) => called === url);
    return JSON.parse(String((call as unknown as [string, RequestInit])[1].body));
  };
  return { bodyOf, fetchMock };
}
