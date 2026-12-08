import type { Plan } from "../../../api/types";
import { useTripStore } from "../../../state/tripStore";
import { verdictText } from "../../verdict/model/copy";
import { errorText, STAGE_TEXT } from "../model/stateMessages";
import styles from "./Status.module.css";

interface Props {
  fetching: boolean;
  error: unknown;
  plan: Plan | undefined;
}

/** One live region for the whole plan: progress, then the verdict, or what went wrong. */
export function PlanStatus({ fetching, error, plan }: Props) {
  const stage = useTripStore((state) => state.stage);
  if (error && !fetching) {
    return (
      <p role="alert" className={styles.error}>
        {errorText(error)}
      </p>
    );
  }
  return (
    <p role="status" className={fetching ? styles.progress : styles.visuallyHidden}>
      {fetching ? STAGE_TEXT[stage] : plan ? verdictText(plan).headline : ""}
    </p>
  );
}
