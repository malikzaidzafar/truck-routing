/** The route lines part-drawn, for the draw-in when a plan arrives. */
import type { FeatureCollection, LineString } from "geojson";

/** Each route's line cut to the first ``fraction`` of its vertices. The shown route is
 * split into runs by risk, so a route's runs share one count, consumed in order.
 *
 * ponytail: cuts by vertex, not by mile, so the line moves faster on straight roads,
 * where the simplified geometry is sparse; cut by mile if that ever reads as uneven. */
export function drawIn<P extends { routeId: string }>(
  routes: FeatureCollection<LineString, P>,
  fraction: number,
): FeatureCollection<LineString, P> {
  const totals = new Map<string, number>();
  for (const { properties, geometry } of routes.features)
    totals.set(
      properties.routeId,
      (totals.get(properties.routeId) ?? 0) + geometry.coordinates.length,
    );
  const left = new Map([...totals].map(([id, total]) => [id, Math.ceil(total * fraction)]));
  const features = routes.features.flatMap((feature) => {
    const id = feature.properties.routeId;
    const keep = Math.min(left.get(id) ?? 0, feature.geometry.coordinates.length);
    left.set(id, (left.get(id) ?? 0) - keep);
    if (keep < 2) return [];
    const coordinates = feature.geometry.coordinates.slice(0, keep);
    return [{ ...feature, geometry: { ...feature.geometry, coordinates } }];
  });
  return { ...routes, features };
}
