import type { Map } from "maplibre-gl";
import { useEffect } from "react";

import type { Plan } from "../../../api/types";
import { planBounds } from "../layers/planData";

/** Keeps the whole plan in view when the map's size changes: a phone turned over, a window
 * resized. Without it the view stays at the old size's zoom and the plan slips off the map. */
export function useRefit(map: Map | null, plan: Plan | undefined, padding: number) {
  useEffect(() => {
    if (!map || !plan) return;
    const refit = () => map.fitBounds(planBounds(plan), { padding, duration: 0 });
    map.on("resize", refit);
    return () => {
      map.off("resize", refit);
    };
  }, [map, plan, padding]);
}
