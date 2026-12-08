/** The browser's half of a plan: Open-Meteo's free tier is limited per IP, so each
 * visitor fetches their own forecast and the API checks it (ARCHITECTURE.md §2). */
import type { WeatherRequest } from "../api/types";

/** One POST per batch of points, answers concatenated in request order. Resolves to null
 * when Open-Meteo can't be used (rate limit, outage, offline): the API then falls back to
 * the National Weather Service and says so. Aborts still reject. */
export async function fetchWeather(
  request: WeatherRequest,
  signal?: AbortSignal,
): Promise<unknown[] | null> {
  const batches: number[][][] = [];
  for (let i = 0; i < request.points.length; i += request.batch_size) {
    batches.push(request.points.slice(i, i + request.batch_size));
  }
  try {
    const answers = await Promise.all(
      batches.map(async (points) => {
        const body = new URLSearchParams({
          ...request.params,
          latitude: points.map((p) => p[0]).join(","),
          longitude: points.map((p) => p[1]).join(","),
        });
        // A form body keeps this a simple CORS request: no preflight round trip.
        const response = await fetch(request.url, { method: "POST", body, signal });
        if (!response.ok) throw new Error(`Open-Meteo answered ${response.status}`);
        const json: unknown = await response.json();
        return Array.isArray(json) ? json : [json];
      }),
    );
    return answers.flat();
  } catch (error) {
    if (signal?.aborted) throw error;
    return null;
  }
}
