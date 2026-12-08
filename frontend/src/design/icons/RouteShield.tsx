import { SHIELD_PATH, SHIELD_VIEWBOX } from "../shields";
import styles from "./icons.module.css";

interface Props {
  routeId: string;
  recommended?: boolean;
}

/** "Route A" as a highway shield. The accent marks the recommended route. Decorative:
 * wherever it appears, the words beside it or its control's label already say it. */
export function RouteShield({ routeId, recommended = false }: Props) {
  return (
    <svg className={styles.shield} viewBox={SHIELD_VIEWBOX} aria-hidden="true">
      <path d={SHIELD_PATH} fill={recommended ? "var(--accent)" : "var(--ink)"} />
      <text
        x="12"
        y="12.5"
        className={styles.shieldLetter}
        fill={recommended ? "var(--on-accent)" : "var(--surface)"}
      >
        {routeId}
      </text>
    </svg>
  );
}
