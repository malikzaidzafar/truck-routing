/** Which route is shown in detail and which checkpoint is under the pointer, shared by the
 * map, the comparison rows and the checkpoint table. */
import { create } from "zustand";

import type { Plan, Route } from "../api/types";

export interface HoveredCheckpoint {
  routeId: string;
  index: number;
}

interface SelectionState {
  /** null follows the plan's recommendation. */
  routeId: string | null;
  hovered: HoveredCheckpoint | null;
  select: (routeId: string | null) => void;
  hover: (hovered: HoveredCheckpoint | null) => void;
}

export const useSelection = create<SelectionState>((set) => ({
  routeId: null,
  hovered: null,
  select: (routeId) => set({ routeId, hovered: null }),
  hover: (hovered) => set({ hovered }),
}));

/** The chosen route, else the recommended one, else the best ranked. */
export function selectedRoute(plan: Plan, routeId: string | null): Route {
  const byId = (id: string | null) => plan.routes.find((route) => route.id === id);
  const route =
    byId(routeId) ?? byId(plan.ranking.recommended) ?? byId(plan.ranking.order[0] ?? null);
  if (!route) throw new Error("A plan always has a route");
  return route;
}
