import type { ImageSource, Map } from "maplibre-gl";
import { useEffect, useMemo } from "react";

import type { Heatmap } from "../../../api/types";
import { useTheme } from "../../../app/theme";
import { rampColor, riskColor, WEATHER_RAMPS } from "../../../design/heatmapRamps";
import { LAST_HOUR, useTimeStore } from "../../../state/timeStore";
import { gridOf, type HeatValues, imageCorners, renderFrame, valuesAt } from "../layers/heatmap";
import { LAYERS } from "../layers/planLayers";
import { styleReady } from "../layers/styleReady";

const FADE_MS = 150;
const FIELDS = {
  risk: "levels",
  wind: "wind_mph",
  rain: "rain_hundredths_in",
  snow: "snow_tenths_in",
} as const;
// Two image layers take turns: the new hour fades in over the old one.
const IDS = ["heatmap-a", "heatmap-b"] as const;

/** Draws the heatmap for the slider's hour. The hour is read with ``subscribe``, outside
 * React; each hour's image is rendered once and kept, so scrubbing back is free. */
export function useHeatmapLayer(map: Map | null, heatmap: Heatmap | undefined) {
  const theme = useTheme((state) => state.theme);
  const layer = useTimeStore((state) => state.layer);
  const grid = useMemo(() => (heatmap ? gridOf(heatmap.points) : null), [heatmap]);

  useEffect(() => {
    if (!map || !heatmap || !grid || layer === "off") return;
    const frames = new globalThis.Map<number, ImageData>();
    const field: HeatValues = FIELDS[layer];
    const frame = (hour: number) => {
      const cached = frames.get(hour);
      if (cached) return cached;
      const values = valuesAt(heatmap, field, hour);
      const colors = values.map((value) =>
        layer === "risk"
          ? riskColor(value, theme)
          : value < 0
            ? null
            : rampColor(WEATHER_RAMPS[layer][theme], value),
      );
      const { width, height, data } = renderFrame(grid, colors);
      const image = new ImageData(data, width, height);
      frames.set(hour, image);
      return image;
    };
    let front: string = IDS[0];
    const show = (hour: number, fade: boolean) => {
      const back = front === IDS[0] ? IDS[1] : IDS[0];
      (map.getSource(back) as ImageSource | undefined)?.updateImage({ image: frame(hour) });
      if (!map.getLayer(back)) return;
      const transition = { duration: fade ? FADE_MS : 0, delay: 0 };
      map.setPaintProperty(back, "raster-opacity-transition", transition);
      map.setPaintProperty(front, "raster-opacity-transition", transition);
      map.setPaintProperty(back, "raster-opacity", 1);
      map.setPaintProperty(front, "raster-opacity", 0);
      front = back;
    };
    const install = () => {
      if (!styleReady(map)) return;
      for (const id of IDS) {
        map.addSource(id, { type: "image", coordinates: imageCorners(grid) });
        const before = map.getLayer(LAYERS.others) ? LAYERS.others : undefined;
        map.addLayer(
          {
            id,
            type: "raster",
            source: id,
            paint: { "raster-opacity": 0, "raster-fade-duration": 0 },
          },
          before,
        );
      }
      front = IDS[0];
      show(useTimeStore.getState().hour, false);
    };
    const remove = () => {
      if (!styleReady(map)) return;
      for (const id of IDS) {
        if (map.getLayer(id)) map.removeLayer(id);
        if (map.getSource(id)) map.removeSource(id);
      }
    };
    // "heatmap-frame" (ARCHITECTURE.md §4.3): the data's arrival to its first frame on screen.
    const begin = performance.now();
    install();
    map.once("render", () => performance.measure("heatmap-frame", { start: begin }));
    map.on("style.load", install);
    // The shown hour renders first; the rest fill in while the browser is idle.
    const later =
      window.requestIdleCallback ?? ((callback: () => void) => window.setTimeout(callback, 16));
    const cancel = window.cancelIdleCallback ?? window.clearTimeout;
    let pending = 0;
    let next = 0;
    const warm = () => {
      while (next <= LAST_HOUR && frames.has(next)) next++;
      if (next > LAST_HOUR) return;
      frame(next);
      pending = later(warm);
    };
    pending = later(warm);
    const unsubscribe = useTimeStore.subscribe((state, previous) => {
      if (state.hour !== previous.hour) show(state.hour, true);
    });
    return () => {
      cancel(pending);
      unsubscribe();
      map.off("style.load", install);
      remove();
    };
  }, [map, heatmap, grid, layer, theme]);
}
