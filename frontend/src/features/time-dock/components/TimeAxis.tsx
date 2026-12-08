import { LAST_HOUR } from "../../../state/timeStore";
import { ticks } from "../model/timeScale";
import styles from "./TimeDock.module.css";

/** Day and hour every 6 hours under the slider, in the starting town's time. */
export function TimeAxis({ start, timeZone }: { start: number; timeZone: string }) {
  return (
    <ol className={styles.axis} aria-hidden="true">
      {ticks(start, timeZone).map((tick) => (
        <li
          key={tick.hour}
          className={styles.tick}
          style={{ left: `${(tick.hour / LAST_HOUR) * 100}%` }}
        >
          {tick.label}
        </li>
      ))}
    </ol>
  );
}
