import type { MilesByLevel } from "../../../api/types";
import { RISK, RISK_ORDER, type RiskKey } from "../../../design/riskTokens";
import { riskMiles } from "../../../lib/format";
import styles from "./Compare.module.css";

const KEYS: readonly RiskKey[] = [...RISK_ORDER, "unknown"];

/** A route's miles at each risk level, Low to No Travel, then Unknown (hatched). */
export function MilesByLevelBar({ miles }: { miles: MilesByLevel }) {
  const present = KEYS.filter((key) => miles[key] > 0);
  const label = present.map((key) => `${RISK[key].label} ${riskMiles(miles[key])} mi`).join(", ");
  return (
    <div role="img" aria-label={`Miles by risk: ${label}`} className={styles.bar}>
      {present.map((key) => (
        <span
          key={key}
          className={styles.barSegment}
          data-level={key}
          style={{ flexGrow: miles[key] }}
        />
      ))}
    </div>
  );
}
