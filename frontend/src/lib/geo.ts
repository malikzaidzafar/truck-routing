/** Distances on a spherical Earth, for drawing; the API does the real geometry. */
const EARTH_RADIUS_MI = 3958.8;
const toRad = (deg: number) => (deg * Math.PI) / 180;

/** Great-circle distance between two [lat, lon] points, in miles. */
export function distanceMi(a: number[], b: number[]): number {
  const [lat1 = 0, lon1 = 0] = a.map(toRad);
  const [lat2 = 0, lon2 = 0] = b.map(toRad);
  const h =
    Math.sin((lat2 - lat1) / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin((lon2 - lon1) / 2) ** 2;
  return 2 * EARTH_RADIUS_MI * Math.asin(Math.sqrt(h));
}

/** Miles from the first point to each point along the line. */
export function cumulativeMiles(points: number[][]): number[] {
  const totals = [0];
  for (let i = 1; i < points.length; i++) {
    totals.push((totals[i - 1] ?? 0) + distanceMi(points[i - 1] ?? [], points[i] ?? []));
  }
  return totals;
}
