import { useTheme } from "../../../app/theme";
import { WEATHER_RAMPS } from "../../../design/heatmapRamps";
import { useTimeStore } from "../../../state/timeStore";
import styles from "./Map.module.css";

/** The scale of the wind, rain or snow heatmap, when one of those is shown. */
export function HeatLegend() {
  const layer = useTimeStore((state) => state.layer);
  const theme = useTheme((state) => state.theme);
  if (layer === "risk" || layer === "off") return null;
  const ramp = WEATHER_RAMPS[layer][theme];
  return (
    <div className={styles.heatLegend}>
      <h3 className={styles.legendTitle}>
        {ramp.label}, {ramp.unit}
      </h3>
      <ul className={styles.ramp}>
        {ramp.stops.map(([value, color]) => (
          <li key={value} className={styles.rampStop}>
            <span className={styles.swatch} style={{ background: color }} />
            {value}
          </li>
        ))}
      </ul>
    </div>
  );
}
