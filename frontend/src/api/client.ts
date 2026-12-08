import { ApiError } from "./errors";
import type {
  Health,
  Heatmap,
  HeatmapReady,
  Place,
  Plan,
  PrepareRequest,
  PrepareResponse,
  Scenario,
} from "./types";

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { Accept: "application/json", "Content-Type": "application/json" },
  });
  const body: unknown = await response.json().catch(() => null);
  if (response.ok) return body as T;
  const error = (body as { error?: { code?: string; message?: string; details?: object } })?.error;
  throw new ApiError(
    response.status,
    error?.code ?? "UNKNOWN",
    error?.message ?? "The server couldn't answer. Try again in a minute.",
    (error?.details ?? {}) as Record<string, unknown>,
  );
}

const post = <T>(path: string, body: unknown, signal?: AbortSignal) =>
  call<T>(path, { method: "POST", body: JSON.stringify(body), signal });

export const api = {
  health: (signal?: AbortSignal) => call<Health>("/api/health", { signal }),
  suggest: (q: string, signal?: AbortSignal) =>
    call<Place[]>(`/api/places/suggest?${new URLSearchParams({ q })}`, { signal }),
  prepare: (trip: PrepareRequest, signal?: AbortSignal) =>
    post<PrepareResponse>("/api/plan/prepare", trip, signal),
  evaluate: (prepareId: string, weather: unknown[] | null, signal?: AbortSignal) =>
    post<Plan>("/api/plan/evaluate", { prepare_id: prepareId, weather }, signal),
  scenarios: (signal?: AbortSignal) => call<Scenario[]>("/api/scenarios", { signal }),
  heatmapPrepare: (prepareId: string, signal?: AbortSignal) =>
    post<HeatmapReady>("/api/heatmap/prepare", { prepare_id: prepareId }, signal),
  heatmapEvaluate: (prepareId: string, weather: unknown[], signal?: AbortSignal) =>
    post<Heatmap>("/api/heatmap/evaluate", { prepare_id: prepareId, weather }, signal),
};
