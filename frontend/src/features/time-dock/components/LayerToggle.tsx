import { type HeatLayer, useTimeStore } from "../../../state/timeStore";
import styles from "./TimeDock.module.css";

const LAYERS: { value: HeatLayer; label: string }[] = [
  { value: "risk", label: "Risk" },
  { value: "wind", label: "Wind" },
  { value: "rain", label: "Rain" },
  { value: "snow", label: "Snow" },
  { value: "off", label: "Off" },
];

/** What the corridor heatmap shows. */
export function LayerToggle() {
  const layer = useTimeStore((state) => state.layer);
  const setLayer = useTimeStore((state) => state.setLayer);
  return (
    <fieldset className={styles.layers}>
      <legend className={styles.visuallyHidden}>Heatmap layer</legend>
      {LAYERS.map((option) => (
        <label key={option.value} className={styles.layer}>
          <input
            type="radio"
            name="heat-layer"
            value={option.value}
            checked={layer === option.value}
            onChange={() => setLayer(option.value)}
          />
          {option.label}
        </label>
      ))}
    </fieldset>
  );
}
