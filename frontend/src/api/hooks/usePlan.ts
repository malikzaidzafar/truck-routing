import { useQuery } from "@tanstack/react-query";

import { useTripStore } from "../../state/tripStore";
import { fetchWeather } from "../../weather/openMeteoClient";
import { api } from "../client";

/** How long the API keeps a prepared plan (services/planning/prepare.py). */
export const PLAN_LIFETIME_MS = 10 * 60 * 1000;

/** The plan for the submitted trip: routes from the API, the forecast from the browser,
 * then the API scores them. In paid mode the API answers in one step. */
export function usePlan() {
  const trip = useTripStore((state) => state.trip);
  return useQuery({
    queryKey: ["plan", trip],
    enabled: trip !== null,
    staleTime: PLAN_LIFETIME_MS,
    gcTime: PLAN_LIFETIME_MS,
    retry: false,
    queryFn: async ({ signal }) => {
      if (!trip) throw new Error("No trip to plan");
      const { setStage } = useTripStore.getState();
      setStage("routes");
      const prepared = await api.prepare(trip, signal);
      if (prepared.plan) return prepared.plan;
      setStage("weather");
      const weather = prepared.weather_request
        ? await fetchWeather(prepared.weather_request, signal)
        : null;
      setStage("scoring");
      return api.evaluate(prepared.prepare_id, weather, signal);
    },
  });
}
