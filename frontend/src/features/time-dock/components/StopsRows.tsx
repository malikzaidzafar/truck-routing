import { useEffect, useRef } from "react";

import type { Plan } from "../../../api/types";
import { selectedRoute, useSelection } from "../../../state/selectionStore";
import { LAST_HOUR, useTimeStore } from "../../../state/timeStore";
import { StopsRow } from "./StopsRow";
import styles from "./TimeDock.module.css";

/** A row per route under the axis, and a playhead that follows the slider. The playhead
 * moves through ``subscribe``, outside React, so scrubbing re-renders nothing. */
export function StopsRows({ plan, start }: { plan: Plan; start: number }) {
  const routeId = useSelection((state) => state.routeId);
  const shownId = selectedRoute(plan, routeId).id;
  const playhead = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const place = (hour: number) => {
      if (playhead.current) playhead.current.style.left = `${(hour / LAST_HOUR) * 100}%`;
    };
    place(useTimeStore.getState().hour);
    return useTimeStore.subscribe((state) => place(state.hour));
  }, []);
  return (
    <div className={styles.rows}>
      <ol className={styles.rowList} aria-label="Stops by route">
        {plan.routes.map((route) => (
          <StopsRow
            key={route.id}
            route={route}
            departure={plan.trip.departure}
            start={start}
            shown={route.id === shownId}
          />
        ))}
      </ol>
      <span ref={playhead} className={styles.playhead} aria-hidden="true" />
    </div>
  );
}
