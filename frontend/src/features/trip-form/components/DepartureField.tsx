import styles from "./TripForm.module.css";

interface Props {
  value: string;
  timeZone: string;
  originChosen: boolean;
  onChange: (value: string) => void;
  error?: string;
}

function zoneName(timeZone: string): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    timeZoneName: "long",
  }).formatToParts();
  return parts.find((part) => part.type === "timeZoneName")?.value ?? timeZone;
}

/** Departure as a wall-clock time where the trip starts. */
export function DepartureField({ value, timeZone, originChosen, onChange, error }: Props) {
  return (
    <div className={styles.field}>
      <label htmlFor="departure" className={styles.label}>
        Departure
      </label>
      <input
        id="departure"
        type="datetime-local"
        className={styles.input}
        value={value}
        aria-invalid={error ? true : undefined}
        aria-describedby={`departure-hint${error ? " departure-error" : ""}`}
        onChange={(event) => onChange(event.target.value)}
      />
      <p id="departure-hint" className={styles.hint}>
        {originChosen ? "Local time at the start" : "Your local time"}: {zoneName(timeZone)}
      </p>
      {error && (
        <p id="departure-error" className={styles.error}>
          {error}
        </p>
      )}
    </div>
  );
}
