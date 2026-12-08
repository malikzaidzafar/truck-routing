import { useQuery } from "@tanstack/react-query";

import { fetchWeather } from "../../weather/openMeteoClient";
import { api } from "../client";
import { ApiError } from "../errors";
import { PLAN_LIFETIME_MS } from "./usePlan";

/** The corridor heatmap for a plan: grid points from the API, their 49 hours of forecast
 * from the browser, scored by the API. Unlike a plan there is no fallback: NWS for 300
 * points would take minutes, so a refused forecast is an error the driver can retry. */
export function useHeatmap(prepareId: string | undefined) {
  return useQuery({
    queryKey: ["heatmap", prepareId],
    enabled: prepareId !== undefined,
    staleTime: PLAN_LIFETIME_MS,
    gcTime: PLAN_LIFETIME_MS,
    retry: false,
    queryFn: async ({ signal }) => {
      if (!prepareId) throw new Error("No plan to map");
      const ready = await api.heatmapPrepare(prepareId, signal);
      if (ready.heatmap) return ready.heatmap;
      const weather = ready.weather_request
        ? await fetchWeather(ready.weather_request, signal)
        : null;
      if (!weather) {
        throw new ApiError(
          0,
          "WEATHER_REFUSED",
          "The forecast service is busy. Try the heatmap again in a minute.",
        );
      }
      return api.heatmapEvaluate(prepareId, weather, signal);
    },
  });
}
