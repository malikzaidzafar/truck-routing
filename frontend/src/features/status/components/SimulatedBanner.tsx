import { usePlan } from "../../../api/hooks/usePlan";
import styles from "./SimulatedBanner.module.css";

/** Always on while a scenario is shown: its weather is made up. */
export function SimulatedBanner() {
  const { data } = usePlan();
  if (data?.weather_source !== "simulated") return null;
  return (
    <p className={styles.banner} role="note">
      <strong>Simulated weather.</strong> The storms are made up for the demo; the routes are real.
    </p>
  );
}
