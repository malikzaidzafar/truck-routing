/** The words for how the hours-of-service stops shape a route. */
import type { Plan, Route } from "../../../api/types";
import { riskMiles, STOP_TEXT, wholeNumber } from "../../../lib/format";
import { formatDuration, formatLocal } from "../../../lib/time";

export const SCHEDULE_LABEL: Record<string, string> = {
  planned: "Rests planned around the weather",
  drive_to_limit: "Drive to each limit, then rest",
  continuous: "No stops, as a plain route planner assumes",
};

const LEVELS = [
  ["no_travel", "No Travel"],
  ["severe", "Severe"],
  ["high", "High"],
] as const;

export const alternative = (route: Route, kind: string) =>
  route.alternatives.find((summary) => summary.kind === kind);

/** "Rest stop at mile 412 from Tue, 6:30 PM MST to Wed, 8:30 AM MST: 2 h earlier and 2 h
 * longer than driving to the limit. Avoids 63 Severe miles, and adds 2 h." Null when no
 * rest moved. */
export function restPlanText(route: Route): string | null {
  const planned = alternative(route, "planned");
  const baseline = alternative(route, "drive_to_limit");
  const moved = route.stops.filter((stop) => stop.earlier_s > 0 || stop.extra_s > 0);
  if (!planned || !baseline || !moved.length) return null;
  const changes = moved.map((stop) => {
    const how = [
      stop.earlier_s > 0 && `${formatDuration(stop.earlier_s)} earlier`,
      stop.extra_s > 0 && `${formatDuration(stop.extra_s)} longer`,
    ].filter(Boolean);
    const when = `from ${formatLocal(stop.start, stop.timezone)} to ${formatLocal(stop.end, stop.timezone)}`;
    return `${STOP_TEXT[stop.activity] ?? stop.activity} at mile ${wholeNumber(stop.mile)} ${when}: ${how.join(" and ")} than driving to the limit.`;
  });
  const avoided = LEVELS.map(
    ([key, label]) => [baseline.miles_by_level[key] - planned.miles_by_level[key], label] as const,
  )
    .filter(([fewer]) => fewer > 0)
    .map(([fewer, label]) => `${riskMiles(fewer)} ${label} miles`);
  const change = planned.total_seconds - baseline.total_seconds;
  const time =
    change > 0
      ? `adds ${formatDuration(change)}`
      : change < 0
        ? `arrives ${formatDuration(-change)} sooner`
        : "takes no longer";
  const outcome = avoided.length
    ? `Avoids ${avoided.join(" and ")}, and ${time}.`
    : `Same risk, and ${time}.`;
  return [...changes, outcome].join(" ");
}

/** When every route is blocked: the first later departure that isn't. */
export function laterDepartureText(plan: Plan, timeZone: string): string | null {
  const later = plan.later_departure;
  if (!later) return null;
  return `Route ${later.route_id} has no No Travel miles if you leave ${formatDuration(later.delay_seconds)} later: ${formatLocal(later.departure, timeZone)}.`;
}
