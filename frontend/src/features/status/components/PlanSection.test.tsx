import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { Profiler } from "react";
import { expect, it, vi } from "vitest";

import { useTimeStore } from "../../../state/timeStore";
import { useTripStore } from "../../../state/tripStore";
import { PLAN } from "../../../test/fixtures";
import { PlanSection } from "./PlanSection";

it("doesn't re-render the panel while the slider scrubs", () => {
  const trip = { ...PLAN.trip, departure: PLAN.trip.departure };
  useTripStore.setState({ trip, editing: false });
  const client = new QueryClient();
  client.setQueryData(["plan", trip], PLAN);
  const commits = vi.fn();
  render(
    <QueryClientProvider client={client}>
      <Profiler id="panel" onRender={commits}>
        <PlanSection />
      </Profiler>
    </QueryClientProvider>,
  );
  expect(screen.getByRole("heading", { name: /Take Route B/ })).toBeInTheDocument();
  commits.mockClear();
  for (let hour = 1; hour <= 48; hour++) act(() => useTimeStore.getState().setHour(hour));
  expect(commits).not.toHaveBeenCalled();
});
