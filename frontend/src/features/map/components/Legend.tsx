import { RiskShape } from "../../../design/icons/RiskShape";
import { RISK, RISK_ORDER } from "../../../design/riskTokens";
import { HeatLegend } from "./HeatLegend";
import styles from "./Map.module.css";

const KEYS = [...RISK_ORDER, "unknown"] as const;

/** Every risk level as shape, colour and name. */
export function Legend() {
  return (
    <section className={styles.legend} aria-labelledby="legend-title">
      <h2 id="legend-title" className={styles.legendTitle}>
        Risk
      </h2>
      <ul className={styles.legendList}>
        {KEYS.map((key) => (
          <li key={key} className={styles.legendItem}>
            <RiskShape level={key} />
            {RISK[key].label}
          </li>
        ))}
      </ul>
      <HeatLegend />
    </section>
  );
}
