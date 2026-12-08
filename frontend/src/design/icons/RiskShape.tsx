import { RISK, type RiskKey } from "../riskTokens";
import styles from "./icons.module.css";

/** A risk level's shape in its colour. Decorative: always shown next to its text label. */
export function RiskShape({ level }: { level: RiskKey }) {
  const { path, mark, hollow } = RISK[level].shape;
  const color = `var(--risk-${level.replace("_", "-")})`;
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
      <path
        d={path}
        fill={hollow ? "none" : color}
        stroke={hollow ? color : "var(--surface)"}
        strokeWidth={hollow ? 2.5 : 1.5}
        strokeLinejoin="round"
      />
      {mark && <path d={mark} fill="var(--surface)" />}
    </svg>
  );
}
