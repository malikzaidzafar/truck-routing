import type { Route } from "../../../api/types";
import { miles, STOP_SHORT, STOP_TEXT } from "../../../lib/format";
import { formatLocal } from "../../../lib/time";
import { stopTimeline } from "../model/stopTimeline";
import styles from "./TimeDock.module.css";

interface Props {
  route: Route;
  departure: string;
  start: number;
  shown: boolean;
}

/** One route's driving and legally required stops, on the slider's time axis. */
export function StopsRow({ route, departure, start, shown }: Props) {
  const { trip, stops } = stopTimeline(route, departure, start);
  const described = stops.map(
    (stop) =>
      `${STOP_TEXT[stop.activity] ?? stop.activity}, ${formatLocal(stop.start, stop.timezone)}, mile ${miles(stop.mile)}`,
  );
  return (
    <li className={styles.stopsRow} data-shown={shown}>
      <div className={styles.stops} aria-hidden="true">
        <span className={styles.rowLabel}>{route.id}</span>
        {trip && (
          <span
            className={styles.drive}
            style={{ left: `${trip.left}%`, width: `${trip.width}%` }}
          />
        )}
        {stops.map((stop, i) => (
          <span
            key={stop.start}
            className={styles.stop}
            data-activity={stop.activity}
            title={described[i]}
            style={{ left: `${stop.left}%`, width: `${stop.width}%` }}
          >
            {shown ? STOP_SHORT[stop.activity] : null}
          </span>
        ))}
      </div>
      <span className={styles.visuallyHidden}>
        {stops.length
          ? `Route ${route.id} stops: ${described.join("; ")}.`
          : `Route ${route.id} needs no stops in these 48 hours.`}
      </span>
    </li>
  );
}
