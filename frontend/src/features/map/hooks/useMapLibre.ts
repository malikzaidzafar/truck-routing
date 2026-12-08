import { AttributionControl, Map, NavigationControl, setWorkerUrl } from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { type RefObject, useEffect, useRef, useState } from "react";

import { useTheme } from "../../../app/theme";
import { basemap } from "../../../design/basemap";

// MapLibre finds its worker next to its own module, which bundling moves; say where it is.
setWorkerUrl(workerUrl);

/** The contiguous United States, west-south to east-north. */
const US_BOUNDS: [[number, number], [number, number]] = [
  [-124.8, 24.4],
  [-66.9, 49.4],
];

/** One MapLibre map for the lifetime of the container, restyled when the theme changes.
 * Gives the map once its style has loaded. */
export function useMapLibre(container: RefObject<HTMLDivElement | null>): Map | null {
  const theme = useTheme((state) => state.theme);
  const [map, setMap] = useState<Map | null>(null);
  const styledFor = useRef(theme);

  useEffect(() => {
    if (!container.current) return;
    const created = new Map({
      container: container.current,
      style: basemap(styledFor.current),
      bounds: US_BOUNDS,
      fitBoundsOptions: { padding: 24 },
      attributionControl: false,
      dragRotate: false,
      pitchWithRotate: false,
    });
    created.touchZoomRotate.disableRotation();
    created.addControl(new NavigationControl({ showCompass: false }), "top-right");
    created.addControl(new AttributionControl({ compact: true }), "bottom-right");
    // "style.load", not "load": the plan layers need only the style, and "load" waits on
    // the basemap tiles, so it never fires if the tile server fails at the wrong moment.
    // A theme change while the first style loads would leave the map showing the wrong one
    // and the plan layers added to a style that is still loading: restyle first, then hand
    // the map out.
    const ready = () => {
      const now = useTheme.getState().theme;
      if (now === styledFor.current) return setMap(created);
      styledFor.current = now;
      created.once("style.load", ready);
      created.setStyle(basemap(now), { diff: false });
    };
    created.once("style.load", ready);
    return () => {
      created.remove();
      setMap(null);
    };
  }, [container]);

  useEffect(() => {
    if (!map || styledFor.current === theme) return;
    styledFor.current = theme;
    // A full reload, not a diff: "style.load" then fires and the plan layers are re-added.
    map.setStyle(basemap(theme), { diff: false });
  }, [map, theme]);

  return map;
}
