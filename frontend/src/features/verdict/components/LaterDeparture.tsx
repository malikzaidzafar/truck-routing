import type { Plan } from "../../../api/types";
import { useTripStore } from "../../../state/tripStore";
import { laterDepartureText } from "../../compare/model/scheduleCopy";
import styles from "./Verdict.module.css";

/** When every route is blocked: the first later departure that isn't, ready to plan. */
export function LaterDeparture({ plan }: { plan: Plan }) {
  const trip = useTripStore((state) => state.trip);
  const timeZone = useTripStore((state) => state.originTimeZone);
  const submit = useTripStore((state) => state.submit);
  const text = laterDepartureText(plan, timeZone);
  const later = plan.later_departure;
  if (!text || !later || !trip) {
    return (
      <p className={styles.detail}>
        No departure in the next 12 hours avoids No Travel conditions on every route.
      </p>
    );
  }
  return (
    <div className={styles.later}>
      <p className={styles.detail}>{text}</p>
      <button
        type="button"
        className={styles.laterButton}
        onClick={() => submit({ ...trip, departure: later.departure }, timeZone)}
      >
        Plan this departure
      </button>
    </div>
  );
}
