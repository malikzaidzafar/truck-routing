import type { Route } from "../../../api/types";
import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK, riskKey } from "../../../design/riskTokens";
import { ADVISORY_TEXT, STOP_TEXT, wholeNumber } from "../../../lib/format";
import { formatDuration, formatLocal } from "../../../lib/time";
import styles from "./RouteDetail.module.css";

/** Every stop the hours-of-service rules call for, in order. */
export function StopList({ route }: { route: Route }) {
  if (!route.stops.length) {
    return <p className={styles.note}>No stops needed: the drive fits in one shift.</p>;
  }
  return (
    <ol className={styles.stops}>
      {route.stops.map((stop) => {
        const seconds = (Date.parse(stop.end) - Date.parse(stop.start)) / 1000;
        const risky = stop.level !== null && stop.level >= 1;
        return (
          <li key={stop.start} className={styles.stop}>
            <span className={styles.stopName}>
              {STOP_TEXT[stop.activity] ?? stop.activity}, {formatDuration(seconds)}
            </span>
            <span>
              Mile {wholeNumber(stop.mile)}, from {formatLocal(stop.start, stop.timezone)}
            </span>
            {risky && (
              <span>
                <RiskShape level={riskKey(stop.level)} /> {RISK[riskKey(stop.level)].label} while
                parked
                {stop.advisories.map((a) => `. ${ADVISORY_TEXT[a] ?? a}`).join("")}
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
