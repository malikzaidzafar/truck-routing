/** Risk shapes, route shields and the rest badge as map images, drawn from the same paths as the panel's
 * SVG icons, in the current theme's colours. */
import type { Map } from "maplibre-gl";

import { RISK, type RiskKey, type Theme } from "../../../design/riskTokens";
import { SHIELD_PATH } from "../../../design/shields";

/** A rest stop: a crescent moon on a rounded square, like a road sign for rest areas. */
const REST_BADGE = "M6 2h12a4 4 0 0 1 4 4v12a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V6a4 4 0 0 1 4-4z";
const REST_MOON = "M13.5 6a6.2 6.2 0 1 0 4.5 10.4a5 5 0 0 1-4.5-10.4z";

const PIXEL_RATIO = 2;

interface Stroke {
  d: string;
  fill?: string;
  stroke?: string;
  width?: number;
}

export const cssVar = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function draw(strokes: Stroke[], width: number, height: number): ImageData {
  const canvas = document.createElement("canvas");
  canvas.width = width * PIXEL_RATIO;
  canvas.height = height * PIXEL_RATIO;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas 2D is unavailable");
  context.scale(PIXEL_RATIO, PIXEL_RATIO);
  context.lineJoin = "round";
  for (const { d, fill, stroke, width: lineWidth } of strokes) {
    const path = new Path2D(d);
    if (stroke && lineWidth) {
      context.strokeStyle = stroke;
      context.lineWidth = lineWidth;
      context.stroke(path);
    }
    if (fill) {
      context.fillStyle = fill;
      context.fill(path);
    }
  }
  return context.getImageData(0, 0, canvas.width, canvas.height);
}

function put(map: Map, name: string, image: ImageData) {
  if (map.hasImage(name)) map.removeImage(name);
  map.addImage(name, image, { pixelRatio: PIXEL_RATIO });
}

export function addPlanImages(map: Map, theme: Theme) {
  const surface = cssVar("--surface");
  for (const key of Object.keys(RISK) as RiskKey[]) {
    const { path, mark, hollow } = RISK[key].shape;
    const color = RISK[key][theme];
    const strokes: Stroke[] = hollow
      ? [
          { d: path, stroke: surface, width: 5 },
          { d: path, stroke: color, width: 2.5 },
        ]
      : [{ d: path, fill: color, stroke: surface, width: 3 }];
    if (mark) strokes.push({ d: mark, fill: surface });
    put(map, `risk-${key}`, draw(strokes, 24, 24));
  }
  const shield = (fill: string) =>
    draw([{ d: SHIELD_PATH, fill, stroke: surface, width: 3 }], 24, 26);
  put(map, "shield", shield(cssVar("--ink")));
  put(map, "shield-recommended", shield(cssVar("--accent")));
  put(
    map,
    "rest",
    draw(
      [
        { d: REST_BADGE, fill: cssVar("--ink"), stroke: surface, width: 3 },
        { d: REST_MOON, fill: surface },
      ],
      24,
      24,
    ),
  );
}
