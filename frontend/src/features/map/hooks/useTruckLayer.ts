import type { GeoJSONSource, Map } from "maplibre-gl";
import { useEffect } from "react";

import type { Plan } from "../../../api/types";
import { useTimeStore } from "../../../state/timeStore";
import { startOf, timeAt } from "../../time-dock/model/timeScale";
import { SOURCES } from "../layers/planLayers";
import { truckPoints } from "../layers/trucks";

/** A truck on each route where it is at the slider's hour; the shown route's stands out.
 * Moves through ``subscribe``, outside React. */
export function useTruckLayer(map: Map | null, plan: Plan | undefined, shownId: string | null) {
  useEffect(() => {
    if (!map) return;
    const place = () => {
      const source = map.getSource(SOURCES.trucks) as GeoJSONSource | undefined;
      if (!source) return;
      if (!plan || !shownId) {
        source.setData({ type: "FeatureCollection", features: [] });
        return;
      }
      const time = timeAt(startOf(plan.trip.departure), useTimeStore.getState().hour);
      source.setData(truckPoints(plan, time, shownId));
    };
    place();
    // Runs after the plan layers' own style.load handler has re-added the source.
    map.on("style.load", place);
    const unsubscribe = useTimeStore.subscribe((state, previous) => {
      if (state.hour !== previous.hour) place();
    });
    return () => {
      unsubscribe();
      map.off("style.load", place);
    };
  }, [map, plan, shownId]);
}
