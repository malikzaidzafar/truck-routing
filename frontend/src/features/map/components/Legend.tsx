import { useLayout } from "../../../app/layout/useLayout";
import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK, RISK_ORDER } from "../../../design/riskTokens";
import { HeatLegend } from "./HeatLegend";
import styles from "./Map.module.css";

const KEYS = [...RISK_ORDER, "unknown"] as const;

/** Every risk level as shape, colour and name. On a phone it folds away to give the map
 * the room, and one tap opens it. */
export function Legend() {
  const folded = useLayout() === "mobile";
  return (
    <details className={styles.legend} open={!folded}>
      <summary className={styles.legendTitle}>Risk key</summary>
      <ul className={styles.legendList}>
        {KEYS.map((key) => (
          <li key={key} className={styles.legendItem}>
            <RiskShape level={key} />
            {RISK[key].label}
          </li>
        ))}
      </ul>
      <HeatLegend />
    </details>
  );
}
