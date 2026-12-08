import { afterEach, expect, it, vi } from "vitest";

import { fetchWeather } from "./openMeteoClient";

const REQUEST = {
  url: "https://api.open-meteo.com/v1/forecast",
  params: { hourly: "rain" },
  points: [
    [41.85, -87.65],
    [40, -90],
    [39.75, -104.95],
  ],
  batch_size: 2,
};

afterEach(() => vi.unstubAllGlobals());

it("posts the points in batches and joins the answers in request order", async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(Response.json([{ n: 1 }, { n: 2 }]))
    .mockResolvedValueOnce(Response.json({ n: 3 }));
  vi.stubGlobal("fetch", fetchMock);
  expect(await fetchWeather(REQUEST)).toEqual([{ n: 1 }, { n: 2 }, { n: 3 }]);
  const body = fetchMock.mock.calls[0]?.[1].body as URLSearchParams;
  expect(body.get("latitude")).toBe("41.85,40");
  expect(body.get("longitude")).toBe("-87.65,-90");
  expect(body.get("hourly")).toBe("rain");
});

it("gives null when Open-Meteo refuses, so the server falls back", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 429 })));
  expect(await fetchWeather(REQUEST)).toBeNull();
});

it("still rejects when the caller aborts", async () => {
  const controller = new AbortController();
  controller.abort();
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new DOMException("aborted", "AbortError")));
  await expect(fetchWeather(REQUEST, controller.signal)).rejects.toThrow("aborted");
});
