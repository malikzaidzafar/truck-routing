import { useTimeStore } from "../../../state/timeStore";
import { hourLabel } from "../model/timeScale";
import styles from "./TimeDock.module.css";

/** The slider's moment in words; the only text that changes while scrubbing. */
export function HourLabel({ start, timeZone }: { start: number; timeZone: string }) {
  const hour = useTimeStore((state) => state.hour);
  return <p className={styles.hourLabel}>{hourLabel(start, hour, timeZone)}</p>;
}
