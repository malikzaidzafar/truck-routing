/** The corridor heatmap as images: one per hour, blended between grid points and laid
 * out in the map's Mercator projection so each cell sits where its point is. */
import type { Heatmap } from "../../../api/types";
import { type RGBA } from "../../../design/heatmapRamps";

/** Image pixels per grid cell: enough for smooth blending, still tiny (about 15k px). */
const PX_PER_CELL = 4;
const UNKNOWN = -1;

export interface Grid {
  spacing: number;
  minLat: number;
  minLon: number;
  rows: number;
  cols: number;
  /** Point index per cell, row-major from the south-west; -1 outside the corridor. */
  cells: Int32Array;
  west: number;
  east: number;
  north: number;
  south: number;
}

/** The API puts grid points on multiples of one spacing; recover the grid from them. */
export function gridOf(points: number[][]): Grid {
  const lats = points.map((p) => p[0] ?? 0);
  const lons = points.map((p) => p[1] ?? 0);
  // The smallest step between distinct coordinates; rounding leaves ±1e-4 of noise.
  const gaps = [lats, lons].flatMap((values) => {
    const sorted = [...new Set(values)].sort((a, b) => a - b);
    return sorted.slice(1).map((value, i) => value - (sorted[i] ?? value));
  });
  const spacing = Math.min(...gaps.filter((gap) => gap > 1e-3), 1);
  const minLat = Math.min(...lats);
  const minLon = Math.min(...lons);
  const rows = Math.round((Math.max(...lats) - minLat) / spacing) + 1;
  const cols = Math.round((Math.max(...lons) - minLon) / spacing) + 1;
  const cells = new Int32Array(rows * cols).fill(-1);
  points.forEach(([lat = 0, lon = 0], index) => {
    cells[Math.round((lat - minLat) / spacing) * cols + Math.round((lon - minLon) / spacing)] =
      index;
  });
  const half = spacing / 2;
  return {
    spacing,
    minLat,
    minLon,
    rows,
    cols,
    cells,
    west: minLon - half,
    east: minLon + (cols - 1) * spacing + half,
    south: minLat - half,
    north: minLat + (rows - 1) * spacing + half,
  };
}

export type HeatValues = "levels" | "wind_mph" | "rain_hundredths_in" | "snow_tenths_in";
const SCALE: Record<HeatValues, number> = {
  levels: 1,
  wind_mph: 1,
  rain_hundredths_in: 100,
  snow_tenths_in: 10,
};

/** Each point's value at ``hour`` in natural units; -1 where the forecast is missing. */
export function valuesAt(heatmap: Heatmap, field: HeatValues, hour: number): number[] {
  const count = heatmap.points.length;
  return heatmap[field]
    .slice(hour * count, (hour + 1) * count)
    .map((v: number) => (v === UNKNOWN ? UNKNOWN : v / SCALE[field]));
}

const mercatorY = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
const latitude = (y: number) => ((2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180) / Math.PI;

/** RGBA pixels for one hour, each blended from the four nearest grid points (premultiplied,
 * so clear neighbours fade the edge instead of darkening it). */
export function renderFrame(grid: Grid, colors: (RGBA | null)[]) {
  const width = grid.cols * PX_PER_CELL;
  const height = grid.rows * PX_PER_CELL;
  const data = new Uint8ClampedArray(width * height * 4);
  const top = mercatorY(grid.north);
  const bottom = mercatorY(grid.south);
  const colorAt = (row: number, col: number) =>
    row < 0 || col < 0 || row >= grid.rows || col >= grid.cols
      ? null
      : (colors[grid.cells[row * grid.cols + col] ?? -1] ?? null);
  // Columns map linearly to longitude, so their grid positions are worked out once.
  const j0s = new Int32Array(width);
  const tjs = new Float64Array(width);
  for (let x = 0; x < width; x++) {
    const fj =
      (grid.west + ((x + 0.5) / width) * (grid.east - grid.west) - grid.minLon) / grid.spacing;
    j0s[x] = Math.floor(fj);
    tjs[x] = fj - Math.floor(fj);
  }
  for (let y = 0; y < height; y++) {
    const lat = latitude(top + ((y + 0.5) / height) * (bottom - top));
    const fi = (lat - grid.minLat) / grid.spacing;
    const i0 = Math.floor(fi);
    const ti = fi - i0;
    for (let x = 0; x < width; x++) {
      const j0 = j0s[x] ?? 0;
      const tj = tjs[x] ?? 0;
      let r = 0;
      let g = 0;
      let b = 0;
      let a = 0;
      const add = (c: RGBA | null, weight: number) => {
        if (!c || weight === 0) return;
        const w = c[3] * weight;
        r += c[0] * w;
        g += c[1] * w;
        b += c[2] * w;
        a += w;
      };
      add(colorAt(i0, j0), (1 - ti) * (1 - tj));
      add(colorAt(i0, j0 + 1), (1 - ti) * tj);
      add(colorAt(i0 + 1, j0), ti * (1 - tj));
      add(colorAt(i0 + 1, j0 + 1), ti * tj);
      const o = (y * width + x) * 4;
      if (a > 0) {
        data[o] = r / a;
        data[o + 1] = g / a;
        data[o + 2] = b / a;
        data[o + 3] = a * 255;
      }
    }
  }
  return { width, height, data };
}

/** The image's corners for MapLibre: top-left, top-right, bottom-right, bottom-left. */
export function imageCorners(
  grid: Grid,
): [[number, number], [number, number], [number, number], [number, number]] {
  return [
    [grid.west, grid.north],
    [grid.east, grid.north],
    [grid.east, grid.south],
    [grid.west, grid.south],
  ];
}
