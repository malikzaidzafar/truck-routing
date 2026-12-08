import { type IntervalMi, INTERVALS_MI } from "../model/validation";
import styles from "./TripForm.module.css";

interface Props {
  value: IntervalMi;
  onChange: (value: IntervalMi) => void;
}

/** How often to check the weather along each route. */
export function IntervalField({ value, onChange }: Props) {
  return (
    <fieldset className={styles.fieldset}>
      <legend className={styles.label}>Checkpoint every</legend>
      <div className={styles.segments}>
        {INTERVALS_MI.map((interval) => (
          <label key={interval} className={styles.segment}>
            <input
              type="radio"
              name="interval"
              value={interval}
              checked={value === interval}
              onChange={() => onChange(interval)}
            />
            {interval} mi
          </label>
        ))}
      </div>
    </fieldset>
  );
}
