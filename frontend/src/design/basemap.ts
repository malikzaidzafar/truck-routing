/** Muted basemaps on OpenFreeMap's OpenMapTiles vector tiles. Neutral greys only, so
 * the risk colours on top are the only colour on the map (ARCHITECTURE.md §4.4). */
import type { MapOptions } from "maplibre-gl";

import type { Theme } from "./riskTokens";

type Style = Exclude<MapOptions["style"], string | undefined>;

interface Palette {
  land: string;
  water: string;
  border: string;
  stateBorder: string;
  road: string;
  roadCase: string;
  label: string;
  minorLabel: string;
  halo: string;
}

const PALETTES: Record<Theme, Palette> = {
  light: {
    land: "#f2f4f5",
    water: "#d6dee3",
    border: "#8f989f",
    stateBorder: "#b3bac0",
    road: "#ffffff",
    roadCase: "#c2c9cf",
    label: "#58626b",
    minorLabel: "#7d868e",
    halo: "#f2f4f5",
  },
  dark: {
    land: "#121518",
    water: "#0c1b23",
    border: "#59626a",
    stateBorder: "#3b434a",
    road: "#2b3237",
    roadCase: "#2f363c",
    label: "#9aa4ad",
    minorLabel: "#737d86",
    halo: "#121518",
  },
};

const NAME = ["coalesce", ["get", "name:en"], ["get", "name"]];
const REGULAR = ["Noto Sans Regular"];
const BOLD = ["Noto Sans Bold"];
const LAND_BORDER = ["all", ["!=", ["get", "maritime"], 1], ["!=", ["get", "disputed"], 1]];

/** Line width growing with zoom from ``low`` at z5 to ``high`` at z14. */
const width = (low: number, high: number) =>
  ["interpolate", ["exponential", 1.5], ["zoom"], 5, low, 14, high] as const;

function roads(p: Palette, classes: string[], minzoom: number, low: number, high: number) {
  const filter = ["match", ["get", "class"], classes, true, false];
  const id = classes[0];
  return [
    {
      id: `${id}-case`,
      type: "line",
      source: "tiles",
      "source-layer": "transportation",
      minzoom,
      filter,
      layout: { "line-join": "round", "line-cap": "round" },
      paint: { "line-color": p.roadCase, "line-width": width(low + 1, high + 2) },
    },
    {
      id,
      type: "line",
      source: "tiles",
      "source-layer": "transportation",
      minzoom,
      filter,
      layout: { "line-join": "round", "line-cap": "round" },
      paint: { "line-color": p.road, "line-width": width(low, high) },
    },
  ];
}

function label(p: Palette, id: string, classes: string[], minzoom: number, size: number) {
  return {
    id,
    type: "symbol",
    source: "tiles",
    "source-layer": "place",
    minzoom,
    filter: ["match", ["get", "class"], classes, true, false],
    layout: {
      "text-field": NAME,
      "text-font": id === "states" ? REGULAR : BOLD,
      "text-size": size,
      "text-letter-spacing": id === "states" ? 0.08 : 0,
      "symbol-sort-key": ["get", "rank"],
    },
    paint: {
      "text-color": id === "states" ? p.minorLabel : p.label,
      "text-halo-color": p.halo,
      "text-halo-width": 1.5,
    },
  };
}

export function basemap(theme: Theme): Style {
  const p = PALETTES[theme];
  const layers = [
    { id: "land", type: "background", paint: { "background-color": p.land } },
    {
      id: "water",
      type: "fill",
      source: "tiles",
      "source-layer": "water",
      paint: { "fill-color": p.water },
    },
    ...roads(p, ["minor", "tertiary", "secondary"], 10, 0.3, 4),
    ...roads(p, ["primary", "trunk"], 6, 0.4, 6),
    ...roads(p, ["motorway"], 3, 0.6, 8),
    {
      id: "state-borders",
      type: "line",
      source: "tiles",
      "source-layer": "boundary",
      filter: ["all", ["==", ["get", "admin_level"], 4], LAND_BORDER],
      paint: { "line-color": p.stateBorder, "line-width": 1, "line-dasharray": [3, 2] },
    },
    {
      id: "country-borders",
      type: "line",
      source: "tiles",
      "source-layer": "boundary",
      filter: ["all", ["==", ["get", "admin_level"], 2], LAND_BORDER],
      paint: { "line-color": p.border, "line-width": 1.2 },
    },
    label(p, "states", ["state"], 3, 12),
    label(p, "towns", ["town"], 8, 12),
    label(p, "cities", ["city"], 4, 13),
  ];
  return {
    version: 8,
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    sources: { tiles: { type: "vector", url: "https://tiles.openfreemap.org/planet" } },
    layers,
  } as Style;
}
