import { EXAMPLE_TRIPS, type ExampleTrip } from "../model/examples";
import styles from "./TripForm.module.css";

/** One-click trips, departing at the next hour. */
export function ExampleTrips({ onPick }: { onPick: (example: ExampleTrip) => void }) {
  return (
    <div className={styles.examples}>
      <h2 className={styles.examplesTitle}>Or plan an example</h2>
      <ul className={styles.exampleList}>
        {EXAMPLE_TRIPS.map((example) => (
          <li key={example.name}>
            <button type="button" className={styles.exampleButton} onClick={() => onPick(example)}>
              {example.name}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
