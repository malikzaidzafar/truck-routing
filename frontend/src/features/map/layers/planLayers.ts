/** The plan's map layers, bottom to top. Line weight and pattern carry the risk level as
 * well as colour (ARCHITECTURE.md §4.4, "Map line"). */
import type { AddLayerObject, ExpressionSpecification } from "maplibre-gl";

import { RISK, type RiskKey, type Theme } from "../../../design/riskTokens";
import { cssVar } from "./icons";

export const SOURCES = {
  routes: "plan-routes",
  checkpoints: "plan-checkpoints",
  trucks: "plan-trucks",
  shields: "plan-shields",
  rests: "plan-rests",
};
export const LAYERS = {
  others: "plan-other-routes",
  casing: "plan-route-casing",
  checkpoints: "plan-checkpoints",
  hover: "plan-checkpoint-hover",
  rests: "plan-rests",
  trucks: "plan-trucks",
  shields: "plan-shields",
};

const SOLID: RiskKey[] = ["low", "moderate", "high", "severe"];
const WIDTH: Record<RiskKey, number> = {
  low: 3,
  moderate: 4,
  high: 5.5,
  severe: 7,
  no_travel: 7,
  unknown: 3,
};
const ROUND = { "line-join": "round", "line-cap": "round" } as const;
const isKey = (keys: string[]): ExpressionSpecification => [
  "in",
  ["get", "key"],
  ["literal", keys],
];

/** A value per risk level. MapLibre's tuple type can't describe a ``match`` built from a
 * list, hence the cast. */
function byKey(pick: (key: RiskKey) => string | number): ExpressionSpecification {
  const pairs = (Object.keys(RISK) as RiskKey[]).flatMap((key) => [key, pick(key)]);
  return ["match", ["get", "key"], ...pairs, pick("unknown")] as unknown as ExpressionSpecification;
}

export function planLayers(theme: Theme): AddLayerObject[] {
  const surface = cssVar("--surface");
  const line = (id: string, keys: string[], paint: object): AddLayerObject =>
    ({
      id,
      type: "line",
      source: SOURCES.routes,
      filter: isKey(keys),
      layout: ROUND,
      paint,
    }) as AddLayerObject;
  return [
    line(LAYERS.others, ["other"], {
      "line-color": cssVar("--ink-2"),
      "line-width": 4,
      "line-opacity": 0.55,
    }),
    line(LAYERS.casing, Object.keys(RISK), {
      "line-color": surface,
      "line-width": byKey((k) => WIDTH[k] + 4),
    }),
    line("plan-route-solid", SOLID, {
      "line-color": byKey((k) => RISK[k][theme]),
      "line-width": byKey((k) => WIDTH[k]),
    }),
    line("plan-route-no-travel", ["no_travel"], {
      "line-color": RISK.no_travel[theme],
      "line-width": WIDTH.no_travel,
      "line-dasharray": [1.2, 0.8],
    }),
    line("plan-route-unknown", ["unknown"], {
      "line-color": RISK.unknown[theme],
      "line-width": WIDTH.unknown,
      "line-dasharray": [0.1, 1.8],
    }),
    {
      id: LAYERS.checkpoints,
      type: "symbol",
      source: SOURCES.checkpoints,
      layout: {
        "icon-image": ["concat", "risk-", ["get", "key"]],
        "icon-size": ["interpolate", ["linear"], ["zoom"], 4, 0.55, 8, 0.8, 11, 1],
        "icon-allow-overlap": true,
        "symbol-sort-key": ["get", "rank"],
      },
    },
    {
      id: LAYERS.hover,
      type: "circle",
      source: SOURCES.checkpoints,
      filter: ["==", ["get", "index"], -1],
      paint: {
        "circle-radius": 14,
        "circle-color": "rgba(0, 0, 0, 0)",
        "circle-stroke-width": 3,
        "circle-stroke-color": cssVar("--accent"),
      },
    },
    {
      id: LAYERS.rests,
      type: "symbol",
      source: SOURCES.rests,
      layout: { "icon-image": "rest", "icon-allow-overlap": true },
    },
    {
      id: LAYERS.trucks,
      type: "circle",
      source: SOURCES.trucks,
      paint: {
        "circle-radius": ["case", ["get", "shown"], 8, 6],
        "circle-color": cssVar("--ink"),
        "circle-stroke-width": 3,
        "circle-stroke-color": ["case", ["get", "shown"], cssVar("--accent"), surface],
      },
    },
    {
      id: LAYERS.shields,
      type: "symbol",
      source: SOURCES.shields,
      layout: {
        "icon-image": ["case", ["get", "recommended"], "shield-recommended", "shield"],
        "icon-size": 1.25,
        "icon-allow-overlap": true,
        "text-allow-overlap": true,
        "text-field": ["get", "routeId"],
        "text-font": ["Noto Sans Bold"],
        "text-size": 14,
        "text-offset": [0, -0.15],
      },
      paint: {
        "text-color": ["case", ["get", "recommended"], cssVar("--on-accent"), surface],
      },
    },
  ];
}
