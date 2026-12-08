import type { KeyboardEvent } from "react";

import { LAST_HOUR, useTimeStore } from "../../../state/timeStore";
import { togglePlay } from "../hooks/usePlayback";
import { hourLabel } from "../model/timeScale";
import styles from "./TimeDock.module.css";

const PAGE_HOURS = 6;

interface Props {
  start: number;
  timeZone: string;
}

/** The 0–48 h slider. Arrows move an hour, Page Up and Page Down six, Home and End to the
 * ends, Space plays and pauses. */
export function Slider({ start, timeZone }: Props) {
  const hour = useTimeStore((state) => state.hour);
  const setHour = useTimeStore((state) => state.setHour);
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "PageUp" || event.key === "PageDown") {
      event.preventDefault();
      setHour(hour + (event.key === "PageUp" ? PAGE_HOURS : -PAGE_HOURS));
    } else if (event.key === " ") {
      event.preventDefault();
      togglePlay();
    }
  };
  return (
    <input
      type="range"
      className={styles.slider}
      min={0}
      max={LAST_HOUR}
      step={1}
      value={hour}
      aria-label="Forecast hour"
      aria-valuetext={hourLabel(start, hour, timeZone)}
      onChange={(event) => setHour(Number(event.target.value))}
      onKeyDown={onKeyDown}
    />
  );
}
