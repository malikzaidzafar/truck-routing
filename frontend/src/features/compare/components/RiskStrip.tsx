import type { Route } from "../../../api/types";
import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK } from "../../../design/riskTokens";
import { wholeNumber } from "../../../lib/format";
import { riskRuns } from "../model/riskRuns";
import styles from "./RouteDetail.module.css";

const PARKED = new Set(["rest_10", "restart_34"]);

/** The route end to end: where each risk level falls, and where the truck rests. */
export function RiskStrip({ route }: { route: Route }) {
  const runs = riskRuns(route);
  const rests = route.stops.filter((stop) => PARKED.has(stop.activity));
  const percent = (mile: number) => `${(mile / route.length_mi) * 100}%`;
  const span = (from: number, to: number) => `miles ${wholeNumber(from)} to ${wholeNumber(to)}`;
  const label = [
    ...runs.map((run) => `${RISK[run.key].label} ${span(run.from, run.to)}`),
    ...rests.map((stop) => `rest stop at mile ${wholeNumber(stop.mile)}`),
  ].join(", ");
  const notable = runs.filter((run) => run.key !== "low");
  return (
    <div className={styles.stripBlock}>
      <div
        className={styles.strip}
        role="img"
        aria-label={`Risk along Route ${route.id}: ${label}`}
      >
        {runs.map((run) => (
          <span
            key={run.from}
            className={styles.run}
            data-level={run.key}
            style={{ left: percent(run.from), width: percent(run.to - run.from) }}
          />
        ))}
        {rests.map((stop) => (
          <span key={stop.start} className={styles.rest} style={{ left: percent(stop.mile) }} />
        ))}
      </div>
      <div className={styles.stripEnds} aria-hidden="true">
        <span>Mile 0</span>
        <span>{wholeNumber(route.length_mi)}</span>
      </div>
      {notable.length > 0 && (
        <ul className={styles.runs}>
          {notable.map((run) => (
            <li key={run.from}>
              <RiskShape level={run.key} /> {RISK[run.key].label}, {span(run.from, run.to)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
