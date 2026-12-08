/** A route's checkpoints merged into runs of one risk level, mile from–to. */
import type { Route } from "../../../api/types";
import { type RiskKey, riskKey } from "../../../design/riskTokens";

export interface Run {
  key: RiskKey;
  from: number;
  to: number;
}

/** Each checkpoint covers the miles around it (``covered_mi``), centred on its mile and
 * clipped to the route, so the runs tile the route end to end. */
export function riskRuns(route: Route): Run[] {
  const runs: Run[] = [];
  let from = 0;
  route.checkpoints.forEach((checkpoint, i) => {
    const next = route.checkpoints[i + 1];
    const to = next ? (checkpoint.mile + next.mile) / 2 : route.length_mi;
    const key = riskKey(checkpoint.level);
    const last = runs[runs.length - 1];
    if (last && last.key === key) last.to = to;
    else runs.push({ key, from, to });
    from = to;
  });
  return runs;
}
