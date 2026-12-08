import type { Checkpoint } from "../../../api/types";
import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK, riskKey } from "../../../design/riskTokens";
import { checkpointNotes, conditionsText, miles } from "../../../lib/format";
import { formatLocal } from "../../../lib/time";
import { useSelection } from "../../../state/selectionStore";
import styles from "./CheckpointTable.module.css";

interface Props {
  routeId: string;
  index: number;
  checkpoint: Checkpoint;
}

/** One checkpoint. Pointing at it marks the same checkpoint on the map. */
export function CheckpointRow({ routeId, index, checkpoint }: Props) {
  const hovered = useSelection(
    (state) => state.hovered?.routeId === routeId && state.hovered.index === index,
  );
  const hover = useSelection((state) => state.hover);
  const key = riskKey(checkpoint.level);
  const text = conditionsText(checkpoint.conditions);
  const notes = checkpointNotes(checkpoint);
  return (
    <tr
      className={styles.row}
      data-hovered={hovered}
      onMouseEnter={() => hover({ routeId, index })}
      onMouseLeave={() => hover(null)}
    >
      <td className={styles.number}>{miles(checkpoint.mile)}</td>
      <td>{formatLocal(checkpoint.eta, checkpoint.timezone)}</td>
      <td>
        <span className={styles.risk}>
          <RiskShape level={key} />
          {RISK[key].label}
        </span>
        {notes.length > 0 && <span className={styles.sub}>{notes.join(". ")}</span>}
      </td>
      <td>
        {text.wind}
        <span className={styles.sub}>Gusts {text.gust}</span>
      </td>
      <td>
        {text.rain}
        <span className={styles.sub}>Snow {text.snow}</span>
      </td>
    </tr>
  );
}
