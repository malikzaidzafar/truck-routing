import type { Map } from "maplibre-gl";

import type { Checkpoint } from "../../../api/types";
import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK, riskKey } from "../../../design/riskTokens";
import { checkpointNotes, conditionsText, wholeNumber } from "../../../lib/format";
import { formatLocal } from "../../../lib/time";
import styles from "./Map.module.css";

interface Props {
  map: Map;
  routeId: string;
  checkpoint: Checkpoint;
}

/** What the truck meets at a checkpoint, at the hour it gets there. */
export function CheckpointTooltip({ map, routeId, checkpoint }: Props) {
  const [lat = 0, lon = 0] = checkpoint.point;
  const { x, y } = map.project([lon, lat]);
  const { clientWidth, clientHeight } = map.getContainer();
  const key = riskKey(checkpoint.level);
  const text = conditionsText(checkpoint.conditions);
  const notes = checkpointNotes(checkpoint);
  return (
    <div
      className={styles.tooltip}
      data-flip-x={x > clientWidth / 2}
      data-flip-y={y > clientHeight / 2}
      style={{ left: x, top: y }}
      role="tooltip"
    >
      <p className={styles.tooltipTitle}>
        <RiskShape level={key} />
        {RISK[key].label}
      </p>
      <p className={styles.tooltipMeta}>
        Route {routeId}, mile {wholeNumber(checkpoint.mile)}, arrives{" "}
        {formatLocal(checkpoint.eta, checkpoint.timezone)}
      </p>
      <dl className={styles.tooltipValues}>
        <dt>Wind</dt>
        <dd>{text.wind}</dd>
        <dt>Gusts</dt>
        <dd>{text.gust}</dd>
        <dt>Rain</dt>
        <dd>{text.rain}</dd>
        <dt>Snow</dt>
        <dd>{text.snow}</dd>
        <dt>Temperature</dt>
        <dd>{text.temperature}</dd>
      </dl>
      {notes.length > 0 && (
        <ul className={styles.tooltipNotes}>
          {notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
