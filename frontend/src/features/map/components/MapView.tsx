import "maplibre-gl/dist/maplibre-gl.css";

import { useRef } from "react";

import { useHeatmap } from "../../../api/hooks/useHeatmap";
import { usePlan } from "../../../api/hooks/usePlan";
import { selectedRoute, useSelection } from "../../../state/selectionStore";
import { useHeatmapLayer } from "../hooks/useHeatmapLayer";
import { FIT_PADDING, useMapLayers } from "../hooks/useMapLayers";
import { useMapLibre } from "../hooks/useMapLibre";
import { useRefit } from "../hooks/useRefit";
import { useTruckLayer } from "../hooks/useTruckLayer";
import { CheckpointTooltip } from "./CheckpointTooltip";
import styles from "./Map.module.css";

export function MapView() {
  const container = useRef<HTMLDivElement>(null);
  const map = useMapLibre(container);
  const query = usePlan();
  const plan = query.isFetching ? undefined : query.data;
  const routeId = useSelection((state) => state.routeId);
  const heatmap = useHeatmap(plan?.prepare_id);
  useMapLayers(map, plan);
  useRefit(map, plan, FIT_PADDING);
  useHeatmapLayer(map, heatmap.data);
  useTruckLayer(map, plan, plan ? selectedRoute(plan, routeId).id : null);
  const hovered = useSelection((state) => state.hovered);
  const checkpoint =
    plan && hovered
      ? plan.routes.find((route) => route.id === hovered.routeId)?.checkpoints[hovered.index]
      : undefined;
  return (
    <div ref={container} className={styles.canvas}>
      {map && hovered && checkpoint && (
        <CheckpointTooltip map={map} routeId={hovered.routeId} checkpoint={checkpoint} />
      )}
    </div>
  );
}
