import type { DriverValues } from "../model/driverHours";
import styles from "./TripForm.module.css";

interface Props {
  value: DriverValues;
  onChange: (value: DriverValues) => void;
  error?: string;
}

const FIELDS: { key: keyof DriverValues; label: string }[] = [
  { key: "drivenH", label: "Driven" },
  { key: "onDutyH", label: "On duty" },
  { key: "cycleH", label: "Cycle" },
];

/** Hours the driver has already used. Closed and blank means a fresh driver. */
export function AdvancedHos({ value, onChange, error }: Props) {
  const describedBy = `driver-hint${error ? " driver-error" : ""}`;
  return (
    <details className={styles.advanced} open={error ? true : undefined}>
      <summary className={styles.label}>Hours already used (optional)</summary>
      <fieldset className={styles.hours}>
        <legend className={styles.visuallyHidden}>Hours already used</legend>
        {FIELDS.map(({ key, label }) => (
          <div key={key} className={styles.field}>
            <label htmlFor={`driver-${key}`} className={styles.label}>
              {label} (h)
            </label>
            <input
              id={`driver-${key}`}
              className={styles.input}
              inputMode="decimal"
              value={value[key]}
              placeholder="0"
              aria-invalid={error ? true : undefined}
              aria-describedby={describedBy}
              onChange={(event) => onChange({ ...value, [key]: event.target.value })}
            />
          </div>
        ))}
      </fieldset>
      <p id="driver-hint" className={styles.hint}>
        Driven since your last 10-hour rest, on duty since your 14-hour window opened, and used of
        your 70 hours in 8 days. Blank means you start fresh.
      </p>
      {error && (
        <p id="driver-error" className={styles.error}>
          {error}
        </p>
      )}
    </details>
  );
}
