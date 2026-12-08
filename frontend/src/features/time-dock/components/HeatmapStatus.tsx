import { useHeatmap } from "../../../api/hooks/useHeatmap";
import { errorText } from "../../status/model/stateMessages";
import styles from "./TimeDock.module.css";

/** Whether the corridor heatmap is coming, here, or needs another try. */
export function HeatmapStatus({ prepareId }: { prepareId: string }) {
  const heatmap = useHeatmap(prepareId);
  if (heatmap.isFetching) {
    return <p className={styles.status}>Getting 48 hours of forecast along the corridor</p>;
  }
  if (heatmap.isError) {
    return (
      <p className={styles.status} role="alert">
        {errorText(heatmap.error)}{" "}
        <button type="button" className={styles.retry} onClick={() => heatmap.refetch()}>
          Try again
        </button>
      </p>
    );
  }
  return null;
}
