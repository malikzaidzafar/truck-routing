import { useScenarios } from "../../../api/hooks/useScenarios";
import type { Scenario } from "../../../api/types";
import styles from "./TripForm.module.css";

/** Simulated storms that show what the app does on a calm day. Recorded routes, no keys. */
export function ScenarioList({ onPick }: { onPick: (scenario: Scenario) => void }) {
  const { data } = useScenarios();
  if (!data?.length) return null;
  return (
    <div className={styles.examples}>
      <h2 className={styles.examplesTitle}>Or try a simulated storm</h2>
      <ul className={styles.exampleList}>
        {data.map((scenario) => (
          <li key={scenario.id}>
            <button
              type="button"
              className={styles.exampleButton}
              aria-describedby={`scenario-${scenario.id}`}
              onClick={() => onPick(scenario)}
            >
              {scenario.title}
            </button>
            <p id={`scenario-${scenario.id}`} className={styles.hint}>
              {scenario.description}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
