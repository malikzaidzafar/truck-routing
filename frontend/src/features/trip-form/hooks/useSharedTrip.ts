import { useEffect, useRef } from "react";

import { useScenarios } from "../../../api/hooks/useScenarios";
import type { Scenario } from "../../../api/types";
import { tripFromSearch } from "../model/tripUrl";
import type { TripValues } from "../model/validation";

/** Plans the trip in the link the page opened with, once: a scenario as soon as the
 * scenarios load, any other trip at once. */
export function useSharedTrip(
  base: TripValues,
  plan: (values: TripValues) => void,
  planScenario: (scenario: Scenario) => void,
) {
  const shared = useRef(tripFromSearch(window.location.search, base));
  const scenarios = useScenarios();
  useEffect(() => {
    const trip = shared.current;
    if (!trip) return;
    if ("values" in trip) {
      shared.current = null;
      plan(trip.values);
      return;
    }
    if (!scenarios.data) return;
    shared.current = null;
    const found = scenarios.data.find((s) => s.id === trip.scenario);
    if (found) planScenario(found);
  }, [plan, planScenario, scenarios.data]);
}
