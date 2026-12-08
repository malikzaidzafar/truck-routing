import { useEffect } from "react";

import { LAST_HOUR, useTimeStore } from "../../../state/timeStore";

/** One forecast hour per step while playing; stops at hour 48. */
const STEP_MS = 600;

export function usePlayback() {
  const playing = useTimeStore((state) => state.playing);
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => {
      const { hour, setHour, setPlaying } = useTimeStore.getState();
      if (hour >= LAST_HOUR) setPlaying(false);
      else setHour(hour + 1);
    }, STEP_MS);
    return () => clearInterval(timer);
  }, [playing]);
}

/** Play from the start again once the end is reached. */
export function togglePlay() {
  const { playing, hour, setHour, setPlaying } = useTimeStore.getState();
  if (!playing && hour >= LAST_HOUR) setHour(0);
  setPlaying(!playing);
}
