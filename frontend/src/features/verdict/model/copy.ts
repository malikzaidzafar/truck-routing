/** The words of the answer: the verdict and why the leader beats each other route. */
import type { Comparison, Plan } from "../../../api/types";
import { riskAverage, riskMiles } from "../../../lib/format";
import { formatDuration } from "../../../lib/time";

export interface VerdictText {
  headline: string;
  detail: string;
}

export function verdictText(plan: Plan): VerdictText {
  const { outcome, recommended } = plan.ranking;
  if (outcome === "recommended" && recommended) {
    const route = plan.routes.find((r) => r.id === recommended);
    const severe = route?.miles_by_level.severe ?? 0;
    const high = route?.miles_by_level.high ?? 0;
    const detail =
      severe || high
        ? `The least risky route, but it still has ${riskMiles(severe)} Severe and ${riskMiles(high)} High miles.`
        : "No Severe or High miles on the way.";
    return { headline: `Take Route ${recommended}`, detail };
  }
  if (outcome === "all_blocked") {
    return {
      headline: "Don't drive this trip at this time",
      detail: "Every route meets No Travel conditions at this departure.",
    };
  }
  return {
    headline: "Not enough weather data to pick a route",
    detail: "More than a quarter of every route has no forecast. Try again shortly.",
  };
}

/** One reason the leader ranks above ``c.route_id``, in the order of the brief's rules. */
export function whyText(leader: string, c: Comparison): string {
  const other = `Route ${c.route_id}`;
  const a = c.leader_value ?? 0;
  const b = c.other_value ?? 0;
  switch (c.criterion) {
    case "severe_miles":
      return `Fewer Severe miles than ${other}: ${riskMiles(a)} against ${riskMiles(b)}.`;
    case "high_miles":
      return `Same Severe miles as ${other}, and fewer High miles: ${riskMiles(a)} against ${riskMiles(b)}.`;
    case "average_risk":
      return `Same Severe and High miles as ${other}, and lower average risk: ${riskAverage(a)} against ${riskAverage(b)} (0 is Low, 4 is No Travel).`;
    case "travel_time":
      return `Same risk as ${other}, and faster: ${formatDuration(a)} against ${formatDuration(b)}.`;
    case "blocked":
      return `${other} meets No Travel conditions.`;
    case "insufficient_data":
      return `${other} has too little weather data to judge.`;
    default:
      return `Route ${leader} and ${other} are equal on every measure.`;
  }
}
