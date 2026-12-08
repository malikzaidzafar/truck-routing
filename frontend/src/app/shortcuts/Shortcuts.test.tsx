import { fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { useSelection } from "../../state/selectionStore";
import { useTimeStore } from "../../state/timeStore";
import { useTripStore } from "../../state/tripStore";
import { serveApp } from "../../test/serveApp";

vi.mock("../../features/map/components/MapView", () => ({ MapView: () => null }));
afterEach(() => {
  vi.unstubAllGlobals();
  useTripStore.setState({ trip: null, editing: true });
  useSelection.setState({ routeId: null, hovered: null });
  useTimeStore.setState({ hour: 0, playing: false });
});

async function planned() {
  serveApp(() => Response.json({ hourly: {} }));
  fireEvent.click(screen.getByRole("button", { name: "Chicago to Denver" }));
  await screen.findByRole("heading", { name: /Take Route B/ });
}

it("shows a route, steps the hour and plays from the keyboard", async () => {
  await planned();
  fireEvent.keyDown(document.body, { key: "a" });
  expect(screen.getByText("Checkpoints on Route A (2)")).toBeInTheDocument();
  fireEvent.keyDown(document.body, { key: "]" });
  fireEvent.keyDown(document.body, { key: "]" });
  fireEvent.keyDown(document.body, { key: "[" });
  expect(useTimeStore.getState().hour).toBe(1);
  fireEvent.keyDown(document.body, { key: "p" });
  expect(screen.getByRole("button", { name: "Pause" })).toBeInTheDocument();
});

it("leaves letters typed into a field alone", async () => {
  await planned();
  fireEvent.click(screen.getByRole("button", { name: "Change trip" }));
  fireEvent.keyDown(screen.getByRole("combobox", { name: "From" }), { key: "a" });
  fireEvent.keyDown(document.body, { key: "a", ctrlKey: true });
  expect(useSelection.getState().routeId).toBeNull();
});

it("lists the shortcuts with the plan", async () => {
  await planned();
  expect(screen.getByText("Keyboard shortcuts")).toBeInTheDocument();
  expect(screen.getByText("Play or pause the forecast")).toBeInTheDocument();
});
