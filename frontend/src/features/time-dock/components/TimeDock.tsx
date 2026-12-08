import { usePlan } from "../../../api/hooks/usePlan";
import { useShortcuts } from "../../../app/shortcuts/useShortcuts";
import { useTripStore } from "../../../state/tripStore";
import { startOf } from "../model/timeScale";
import { HeatmapStatus } from "./HeatmapStatus";
import { HourLabel } from "./HourLabel";
import { LayerToggle } from "./LayerToggle";
import { PlayButton } from "./PlayButton";
import { Slider } from "./Slider";
import { StopsRows } from "./StopsRows";
import { TimeAxis } from "./TimeAxis";
import styles from "./TimeDock.module.css";

/** The time dock under the map: one time axis for the heatmap and the trucks. */
export function TimeDock() {
  const query = usePlan();
  const plan = query.isFetching ? undefined : query.data;
  useShortcuts(plan);
  const timeZone = useTripStore((state) => state.originTimeZone);
  const start = plan ? startOf(plan.trip.departure) : 0;
  return (
    <section className={styles.dock} aria-labelledby="dock-title">
      <div className={styles.header}>
        <h2 id="dock-title" className={styles.title}>
          Weather by hour
        </h2>
        {plan && <HourLabel start={start} timeZone={timeZone} />}
        {plan && <LayerToggle />}
      </div>
      {plan ? (
        <>
          <div className={styles.controls}>
            <PlayButton />
            <div className={styles.track}>
              <Slider start={start} timeZone={timeZone} />
              <TimeAxis start={start} timeZone={timeZone} />
              <StopsRows plan={plan} start={start} />
            </div>
          </div>
          <HeatmapStatus prepareId={plan.prepare_id} />
        </>
      ) : (
        <p className={styles.empty}>
          Plan a trip to see the risk along each route, hour by hour, over the next 48 hours.
        </p>
      )}
    </section>
  );
}
