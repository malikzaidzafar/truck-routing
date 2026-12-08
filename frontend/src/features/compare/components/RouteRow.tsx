import type { Route } from "../../../api/types";
import { RouteShield } from "../../../design/icons/RouteShield";
import { miles, riskMiles } from "../../../lib/format";
import { formatDuration } from "../../../lib/time";
import styles from "./Compare.module.css";
import { MilesByLevelBar } from "./MilesByLevelBar";

interface Props {
  route: Route;
  recommended: boolean;
  selected: boolean;
  onSelect: () => void;
}

const GROUP_NOTE: Record<string, string> = {
  blocked: "Meets No Travel",
  insufficient_data: "Too little forecast",
};

/** A route's row: pick it to show it on the map and in the checkpoint table. */
export function RouteRow({ route, recommended, selected, onSelect }: Props) {
  return (
    <tbody className={styles.route} data-selected={selected}>
      <tr>
        <th scope="row" className={styles.routeCell}>
          <button
            type="button"
            className={styles.routeButton}
            aria-pressed={selected}
            aria-label={`Show route ${route.id}${recommended ? ", recommended" : ""}`}
            onClick={onSelect}
          >
            <RouteShield routeId={route.id} recommended={recommended} />
          </button>
        </th>
        <td>
          {formatDuration(route.total_seconds)}
          <span className={styles.sub}>{miles(route.length_mi)}</span>
        </td>
        <td className={styles.number}>{riskMiles(route.miles_by_level.severe)}</td>
        <td className={styles.number}>{riskMiles(route.miles_by_level.high)}</td>
      </tr>
      <tr>
        <td colSpan={4} className={styles.barCell}>
          <MilesByLevelBar miles={route.miles_by_level} />
          {GROUP_NOTE[route.group] && <span className={styles.sub}>{GROUP_NOTE[route.group]}</span>}
        </td>
      </tr>
    </tbody>
  );
}
