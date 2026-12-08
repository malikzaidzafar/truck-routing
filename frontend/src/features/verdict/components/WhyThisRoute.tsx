import type { Comparison } from "../../../api/types";
import { whyText } from "../model/copy";
import styles from "./Verdict.module.css";

/** One line per other route, naming the rule from the brief that decided it. */
export function WhyThisRoute({ leader, why }: { leader: string; why: Comparison[] }) {
  return (
    <div>
      <h3 className={styles.whyTitle}>Why Route {leader}</h3>
      <ul className={styles.why}>
        {why.map((comparison) => (
          <li key={comparison.route_id}>{whyText(leader, comparison)}</li>
        ))}
      </ul>
    </div>
  );
}
