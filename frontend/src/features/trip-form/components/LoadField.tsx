import { pounds } from "../../../lib/format";
import { MAX_CARGO_LB, TRUCK_TARE_LB } from "../model/validation";
import styles from "./TripForm.module.css";

/** Federal gross vehicle weight limit on Interstates (23 CFR 658.17). */
const GROSS_LIMIT_LB = 80_000;

interface Props {
  value: string;
  onChange: (value: string) => void;
  error?: string;
}

function grossHint(value: string): string {
  const cargo = Number(value);
  if (value.trim() === "" || !Number.isFinite(cargo) || cargo < 0) {
    return `Cargo only, up to ${pounds(MAX_CARGO_LB)}.`;
  }
  const gross = cargo + TRUCK_TARE_LB;
  const over = gross > GROSS_LIMIT_LB ? `, over the ${pounds(GROSS_LIMIT_LB)} federal limit` : "";
  return `About ${pounds(gross)} gross with a ${pounds(TRUCK_TARE_LB)} truck${over}.`;
}

export function LoadField({ value, onChange, error }: Props) {
  return (
    <div className={styles.field}>
      <label htmlFor="cargo" className={styles.label}>
        Load weight (lb)
      </label>
      <input
        id="cargo"
        className={styles.input}
        inputMode="numeric"
        value={value}
        placeholder="42000"
        aria-invalid={error ? true : undefined}
        aria-describedby={`cargo-hint${error ? " cargo-error" : ""}`}
        onChange={(event) => onChange(event.target.value)}
      />
      <p id="cargo-hint" className={styles.hint}>
        {grossHint(value)}
      </p>
      {error && (
        <p id="cargo-error" className={styles.error}>
          {error}
        </p>
      )}
    </div>
  );
}
