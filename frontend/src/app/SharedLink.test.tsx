import { cleanup, fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { useSelection } from "../state/selectionStore";
import { useTripStore } from "../state/tripStore";
import { SCENARIO, serveApp } from "../test/serveApp";

vi.mock("../features/map/components/MapView", () => ({ MapView: () => null }));
afterEach(() => {
  vi.unstubAllGlobals();
  useTripStore.setState({ trip: null, editing: true });
  useSelection.setState({ routeId: null, hovered: null });
});

it("puts the planned trip in the address and plans it again from there", async () => {
  serveApp(() => Response.json({ hourly: {} }));
  fireEvent.click(screen.getByRole("button", { name: "Chicago to Denver" }));
  await screen.findByRole("heading", { name: /Take Route B/ });
  const link = window.location.search;
  expect(new URLSearchParams(link).get("from")).toMatch(/,America\/Chicago,Chicago, IL$/);

  // Open the link in a fresh page.
  cleanup();
  useTripStore.setState({ trip: null, editing: true });
  window.history.replaceState(null, "", `/${link}`);
  const { bodyOf } = serveApp(() => Response.json({ hourly: {} }));
  await screen.findByRole("heading", { name: /Take Route B/ });
  expect(bodyOf("/api/plan/prepare")).toMatchObject({
    origin: { label: "Chicago, IL" },
    destination: { label: "Denver, CO" },
  });
});

it("opens a scenario link as that scenario's next departure", async () => {
  window.history.replaceState(null, "", "/?scenario=wyoming-wind");
  const { bodyOf } = serveApp(() => Response.json({}));
  await screen.findByRole("heading", { name: /Take Route B/ });
  expect(bodyOf("/api/plan/prepare")).toMatchObject({
    scenario: "wyoming-wind",
    departure: SCENARIO.departure,
  });
});

it("copies the link and says so", async () => {
  const writeText = vi.fn(async () => {});
  vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } });
  serveApp(() => Response.json({ hourly: {} }));
  fireEvent.click(screen.getByRole("button", { name: "Chicago to Denver" }));
  fireEvent.click(await screen.findByRole("button", { name: "Copy link" }));
  expect(await screen.findByText(/Link copied/)).toBeInTheDocument();
  expect(writeText).toHaveBeenCalledWith(window.location.href);
});
