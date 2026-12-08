import type { Plan } from "../../../api/types";
import { selectedRoute, useSelection } from "../../../state/selectionStore";
import styles from "./Compare.module.css";
import { RouteRow } from "./RouteRow";

/** The routes in ranked order, in aligned rows. */
export function RouteComparison({ plan }: { plan: Plan }) {
  const { routeId, select } = useSelection();
  const shown = selectedRoute(plan, routeId).id;
  const byId = new Map(plan.routes.map((route) => [route.id, route]));
  return (
    <table className={styles.table}>
      <caption className={styles.caption}>Routes, best first</caption>
      <thead>
        <tr>
          <th scope="col">Route</th>
          <th scope="col">Drive</th>
          <th scope="col" className={styles.number}>
            Severe mi
          </th>
          <th scope="col" className={styles.number}>
            High mi
          </th>
        </tr>
      </thead>
      {plan.ranking.order.map((id) => {
        const route = byId.get(id);
        return (
          route && (
            <RouteRow
              key={id}
              route={route}
              recommended={id === plan.ranking.recommended}
              selected={id === shown}
              onSelect={() => select(id)}
            />
          )
        );
      })}
    </table>
  );
}
