import type { Route } from "../../../api/types";
import { riskMiles } from "../../../lib/format";
import { formatLocal } from "../../../lib/time";
import { SCHEDULE_LABEL } from "../model/scheduleCopy";
import styles from "./RouteDetail.module.css";

/** The same route under each schedule: the planned rests, driving to each limit, and no
 * stops at all. Only the planned one is used for the ranking. */
export function ScheduleComparison({ route }: { route: Route }) {
  const timeZone = route.checkpoints[route.checkpoints.length - 1]?.timezone ?? "UTC";
  return (
    <details className={styles.details}>
      <summary className={styles.summary}>Compare with other schedules</summary>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Schedule</th>
            <th scope="col">Arrives</th>
            <th scope="col" className={styles.number}>
              Severe mi
            </th>
            <th scope="col" className={styles.number}>
              High mi
            </th>
          </tr>
        </thead>
        <tbody>
          {route.alternatives.map((summary) => (
            <tr key={summary.kind}>
              <th scope="row">{SCHEDULE_LABEL[summary.kind] ?? summary.kind}</th>
              <td>{formatLocal(summary.arrival, timeZone)}</td>
              <td className={styles.number}>{riskMiles(summary.miles_by_level.severe)}</td>
              <td className={styles.number}>{riskMiles(summary.miles_by_level.high)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}
