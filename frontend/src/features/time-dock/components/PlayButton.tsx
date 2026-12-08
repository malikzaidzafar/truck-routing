import { useTimeStore } from "../../../state/timeStore";
import { togglePlay, usePlayback } from "../hooks/usePlayback";
import styles from "./TimeDock.module.css";

export function PlayButton() {
  usePlayback();
  const playing = useTimeStore((state) => state.playing);
  return (
    <button type="button" className={styles.play} onClick={togglePlay}>
      <svg viewBox="0 0 16 16" aria-hidden="true" className={styles.playIcon}>
        <path d={playing ? "M4 3h3v10H4zM9 3h3v10H9z" : "M4 2.5v11l9-5.5z"} />
      </svg>
      {playing ? "Pause" : "Play"}
    </button>
  );
}
