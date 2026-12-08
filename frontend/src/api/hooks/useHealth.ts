import { useQuery } from "@tanstack/react-query";

import { api } from "../client";

/** Called on page load so a cold server starts waking before the first trip is planned. */
export function useHealth() {
  return useQuery({ queryKey: ["health"], queryFn: ({ signal }) => api.health(signal) });
}
