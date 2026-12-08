import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { useSelection } from "../state/selectionStore";
import { useTripStore } from "../state/tripStore";
import { PLAN, PREPARED } from "../test/fixtures";
import { SCENARIO, serveApp as serve } from "../test/serveApp";

vi.mock("../features/map/components/MapView", () => ({ MapView: () => null }));
afterEach(() => {
  vi.unstubAllGlobals();
  useTripStore.setState({ trip: null, editing: true });
  useSelection.setState({ routeId: null, hovered: null });
});

it("plans a trip: routes, the browser's forecast, then the verdict and why", async () => {
  const { bodyOf } = serve(() => Response.json({ hourly: {} }));
  fireEvent.click(screen.getByRole("button", { name: "Chicago to Denver" }));
  expect(await screen.findByRole("heading", { name: /Take Route B/ })).toBeInTheDocument();
  expect(screen.getByText("Fewer Severe miles than Route A: 0 against 42.")).toBeInTheDocument();
  expect(screen.getByText(/the National Weather Service forecast at each/)).toBeInTheDocument();
  expect(bodyOf("/api/plan/evaluate")).toEqual({
    prepare_id: PLAN.prepare_id,
    weather: [{ hourly: {} }],
  });
  const rows = screen.getAllByRole("button", { name: /^Show route/ });
  expect(rows.map((row) => row.getAttribute("aria-label"))).toEqual([
    "Show route B, recommended",
    "Show route A",
  ]);
  fireEvent.click(rows[1] as HTMLElement);
  expect(screen.getByText("Checkpoints on Route A (2)")).toBeInTheDocument();
});

it("lets the server fall back when Open-Meteo refuses the browser", async () => {
  const { bodyOf } = serve(() => new Response(null, { status: 429 }));
  fireEvent.click(screen.getByRole("button", { name: "Chicago to Denver" }));
  await screen.findByRole("heading", { name: /Take Route B/ });
  expect(bodyOf("/api/plan/evaluate")).toEqual({ prepare_id: PLAN.prepare_id, weather: null });
});

it("says what's missing instead of planning an incomplete trip", async () => {
  serve(() => Response.json({}));
  fireEvent.click(screen.getByRole("button", { name: "Plan trip" }));
  expect(screen.getByText("Pick a starting town from the list.")).toBeInTheDocument();
  expect(screen.getByText("Enter a load from 0 to 50,000 lb.")).toBeInTheDocument();
});

it("picks a place from the search with the keyboard", async () => {
  serve(() => Response.json({}));
  const to = screen.getByRole("combobox", { name: "To" });
  fireEvent.change(to, { target: { value: "Denv" } });
  const list = await screen.findByRole("listbox", { name: "To" });
  expect(within(list).getByRole("option", { name: "Denver, CO" })).toBeInTheDocument();
  fireEvent.keyDown(to, { key: "ArrowDown" });
  fireEvent.keyDown(to, { key: "Enter" });
  expect(to).toHaveValue("Denver, CO");
  expect(to).toHaveAttribute("aria-expanded", "false");
});

it("plans a simulated scenario in one step and labels its weather", async () => {
  const simulated = { ...PLAN, weather_source: "simulated", notices: ["simulated_weather"] };
  const { bodyOf, fetchMock } = serve(() => Response.json({}), {
    ...PREPARED,
    weather_request: null,
    plan: simulated,
  });
  fireEvent.click(await screen.findByRole("button", { name: "Wyoming wind" }));
  expect(await screen.findByRole("heading", { name: /Take Route B/ })).toBeInTheDocument();
  expect(screen.getByRole("note")).toHaveTextContent("Simulated weather.");
  expect(bodyOf("/api/plan/prepare")).toMatchObject({
    scenario: "wyoming-wind",
    cargo_lb: 42000,
    departure: SCENARIO.departure,
  });
  const urls = fetchMock.mock.calls.map(([url]) => url);
  expect(urls.some((url) => url.startsWith("https://api.open-meteo.com"))).toBe(false);
  expect(urls).not.toContain("/api/plan/evaluate");
});
