/** What the app says while it works, when it can't, and about how it got its answer. */
import { ApiError } from "../../../api/errors";
import type { PlanStage } from "../../../state/tripStore";

export const STAGE_TEXT: Record<PlanStage, string> = {
  routes: "Finding three truck routes",
  weather: "Getting the hourly forecast along each route",
  scoring: "Scoring every checkpoint",
};

export const NOTICE_TEXT: Record<string, string> = {
  over_gross_limit:
    "This load puts the truck over the 80,000 lb federal gross limit. Routes are planned anyway.",
  fewer_routes: "Fewer than three distinct routes exist for this trip.",
  routing_fallback:
    "Truck routing was unavailable, so these are car routes with truck speeds. They may use roads closed to trucks.",
  weather_fallback:
    "The forecast came from the National Weather Service. Its rain and snow are 6-hour averages.",
  weather_unavailable: "No forecast could be fetched, so every checkpoint is Unknown.",
  simulated_weather:
    "Simulated weather: the storms in this scenario are made up for the demo. The routes are real, recorded from OSRM.",
};

export function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "RATE_LIMITED")
      return "Too many trips planned at once. Wait a minute and try again.";
    return error.message;
  }
  return "The planner couldn't be reached. Check the connection and try again.";
}
