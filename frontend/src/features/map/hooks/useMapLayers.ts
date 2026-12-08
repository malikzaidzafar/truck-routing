import type { GeoJSONSource, Map, MapLayerMouseEvent } from "maplibre-gl";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";

import type { Plan } from "../../../api/types";
import { useTheme } from "../../../app/theme";
import { selectedRoute, useSelection } from "../../../state/selectionStore";
import { drawIn } from "../layers/drawIn";
import { addPlanImages } from "../layers/icons";
import { planBounds, type PlanData, planData } from "../layers/planData";
import { LAYERS, planLayers, SOURCES } from "../layers/planLayers";
import { styleReady } from "../layers/styleReady";

const EMPTY: PlanData = {
  routes: { type: "FeatureCollection", features: [] },
  checkpoints: { type: "FeatureCollection", features: [] },
  shields: { type: "FeatureCollection", features: [] },
  rests: { type: "FeatureCollection", features: [] },
};
export const FIT_PADDING = 64;
const FIT_MS = 900;
const DRAW_MS = 700;
const FRAME_MS = 1000 / 60;
const easeOut = (t: number) => 1 - (1 - t) ** 3;
const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function setData(map: Map, data: PlanData) {
  (map.getSource(SOURCES.routes) as GeoJSONSource | undefined)?.setData(data.routes);
  (map.getSource(SOURCES.checkpoints) as GeoJSONSource | undefined)?.setData(data.checkpoints);
  (map.getSource(SOURCES.shields) as GeoJSONSource | undefined)?.setData(data.shields);
  (map.getSource(SOURCES.rests) as GeoJSONSource | undefined)?.setData(data.rests);
}

function setHover(map: Map, index: number) {
  if (map.getLayer(LAYERS.hover)) map.setFilter(LAYERS.hover, ["==", ["get", "index"], index]);
}

/** Keeps the plan on the map: data when the plan or the shown route changes, the hover
 * ring when the pointer moves, everything again after a theme change reloads the style.
 * A new plan fits the view and draws its routes in, then shows the markers. */
export function useMapLayers(map: Map | null, plan: Plan | undefined) {
  const routeId = useSelection((state) => state.routeId);
  const hovered = useSelection((state) => state.hovered);
  const shownId = plan ? selectedRoute(plan, routeId).id : null;
  const data = useMemo(() => (plan && shownId ? planData(plan, shownId) : EMPTY), [plan, shownId]);
  const hoverIndex = hovered && hovered.routeId === shownId ? hovered.index : -1;
  const latest = useRef({ data, hoverIndex });
  const drawing = useRef(false);
  // Before the passive effects below, so the draw-in's first frame sees the new plan.
  useLayoutEffect(() => {
    latest.current = { data, hoverIndex };
  });

  useEffect(() => {
    if (!map) return;
    const install = () => {
      if (!styleReady(map)) return;
      addPlanImages(map, useTheme.getState().theme);
      for (const id of Object.values(SOURCES))
        map.addSource(id, { type: "geojson", data: EMPTY.routes });
      for (const layer of planLayers(useTheme.getState().theme)) map.addLayer(layer);
      setData(map, latest.current.data);
      setHover(map, latest.current.hoverIndex);
    };
    install();
    map.on("style.load", install);
    const { hover, select } = useSelection.getState();
    const onMove = (event: MapLayerMouseEvent) => {
      const properties = event.features?.[0]?.properties;
      if (properties)
        hover({ routeId: String(properties.routeId), index: Number(properties.index) });
      map.getCanvas().style.cursor = "pointer";
    };
    const onLeave = () => {
      hover(null);
      map.getCanvas().style.cursor = "";
    };
    const onPick = (event: MapLayerMouseEvent) => {
      const id = event.features?.[0]?.properties.routeId;
      if (id) select(String(id));
    };
    map.on("mousemove", LAYERS.checkpoints, onMove);
    map.on("mouseleave", LAYERS.checkpoints, onLeave);
    map.on("click", LAYERS.others, onPick);
    map.on("click", LAYERS.shields, onPick);
    return () => {
      map.off("style.load", install);
      map.off("mousemove", LAYERS.checkpoints, onMove);
      map.off("mouseleave", LAYERS.checkpoints, onLeave);
      map.off("click", LAYERS.others, onPick);
      map.off("click", LAYERS.shields, onPick);
    };
  }, [map]);

  useEffect(() => {
    if (!map || !plan) return;
    const begin = performance.now();
    // "route-paint" (ARCHITECTURE.md §4.3): the plan's arrival to the first frame with a route.
    const painted = () => {
      if (!map.queryRenderedFeatures({ layers: [LAYERS.casing, LAYERS.others] }).length) return;
      map.off("render", painted);
      performance.measure("route-paint", { start: begin });
    };
    map.on("render", painted);
    map.fitBounds(planBounds(plan), {
      padding: FIT_PADDING,
      duration: reducedMotion() ? 0 : FIT_MS,
    });
    let frame = 0;
    if (!reducedMotion()) {
      const routes = map.getSource(SOURCES.routes) as GeoJSONSource | undefined;
      drawing.current = true;
      // The first frame goes out now, not on the next animation frame, in place of
      // clearing the routes first: one round trip less to the map's worker.
      setData(map, {
        ...EMPTY,
        routes: drawIn(latest.current.data.routes, easeOut(FRAME_MS / DRAW_MS)),
      });
      frame = requestAnimationFrame(function step(now) {
        const t = Math.min((now - begin) / DRAW_MS, 1);
        if (t === 1) {
          drawing.current = false;
          return setData(map, latest.current.data);
        }
        routes?.setData(drawIn(latest.current.data.routes, easeOut(t)));
        frame = requestAnimationFrame(step);
      });
    }
    return () => {
      map.off("render", painted);
      cancelAnimationFrame(frame);
      drawing.current = false;
    };
  }, [map, plan]);

  // While a new plan draws in, the draw-in owns the data: sending the whole plan as well
  // would make the map's worker index it once for nothing before the first frame.
  useEffect(() => {
    if (map && !drawing.current) setData(map, data);
  }, [map, data]);

  useEffect(() => {
    if (map) setHover(map, hoverIndex);
  }, [map, hoverIndex]);
}
