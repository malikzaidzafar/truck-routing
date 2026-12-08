import { useQuery } from "@tanstack/react-query";

import { api } from "../client";

const CACHE_MS = 60 * 60 * 1000;

/** The simulated demo scenarios, each with its next departure. */
export function useScenarios() {
  return useQuery({
    queryKey: ["scenarios"],
    queryFn: ({ signal }) => api.scenarios(signal),
    staleTime: CACHE_MS,
  });
}
