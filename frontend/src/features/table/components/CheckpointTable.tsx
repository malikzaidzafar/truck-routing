import type { Route } from "../../../api/types";
import { CheckpointRow } from "./CheckpointRow";
import styles from "./CheckpointTable.module.css";

/** Every checkpoint of the shown route: the map's content as a table. */
export function CheckpointTable({ route }: { route: Route }) {
  return (
    <details className={styles.details}>
      <summary className={styles.summary}>
        Checkpoints on Route {route.id} ({route.checkpoints.length})
      </summary>
      <div className={styles.scroller}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col" className={styles.number}>
                Mile
              </th>
              <th scope="col">Arrives</th>
              <th scope="col">Risk</th>
              <th scope="col">Wind</th>
              <th scope="col">Rain</th>
            </tr>
          </thead>
          <tbody>
            {route.checkpoints.map((checkpoint, index) => (
              <CheckpointRow
                key={checkpoint.mile}
                routeId={route.id}
                index={index}
                checkpoint={checkpoint}
              />
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
