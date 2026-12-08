import type { Plan } from "../../api/types";
import { RouteShield } from "../../design/icons/RouteShield";
import { verdictText } from "../../features/verdict/model/copy";
import styles from "./Shell.module.css";

/** The answer in the phone sheet's header, so it shows without opening the sheet. The full
 * verdict is in the panel below; this one is for the eye only. */
export function SheetVerdict({ plan }: { plan: Plan }) {
  const { headline, detail } = verdictText(plan);
  const { recommended } = plan.ranking;
  return (
    <div className={styles.sheetVerdict} data-tone={recommended ? "go" : "stop"} aria-hidden="true">
      <p className={styles.sheetHeadline}>
        {recommended && <RouteShield routeId={recommended} onSign />}
        {headline}
      </p>
      <p className={styles.sheetDetail}>{detail}</p>
    </div>
  );
}
