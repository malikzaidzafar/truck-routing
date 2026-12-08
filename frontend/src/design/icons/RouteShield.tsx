import { SHIELD_PATH, SHIELD_VIEWBOX } from "../shields";
import styles from "./icons.module.css";

interface Props {
  routeId: string;
  recommended?: boolean;
  /** On the green or black sign, where the accent would vanish: drawn in reverse. */
  onSign?: boolean;
}

/** "Route A" as a highway shield. The accent marks the recommended route. Decorative:
 * wherever it appears, the words beside it or its control's label already say it. */
export function RouteShield({ routeId, recommended = false, onSign = false }: Props) {
  const fill = onSign ? "var(--on-accent)" : recommended ? "var(--accent)" : "var(--ink)";
  const letter = onSign ? "var(--accent)" : recommended ? "var(--on-accent)" : "var(--surface)";
  return (
    <svg className={styles.shield} viewBox={SHIELD_VIEWBOX} aria-hidden="true">
      <path d={SHIELD_PATH} fill={fill} />
      <text x="12" y="12.5" className={styles.shieldLetter} fill={letter}>
        {routeId}
      </text>
    </svg>
  );
}
