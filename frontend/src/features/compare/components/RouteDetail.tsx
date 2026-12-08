import type { Route } from "../../../api/types";
import { restPlanText } from "../model/scheduleCopy";
import { RiskStrip } from "./RiskStrip";
import styles from "./RouteDetail.module.css";
import { ScheduleComparison } from "./ScheduleComparison";
import { StopList } from "./StopList";

/** The shown route along the way: its risk by mile, its stops and why they fall there. */
export function RouteDetail({ route }: { route: Route }) {
  const restPlan = restPlanText(route);
  return (
    <section className={styles.detail} aria-labelledby="route-detail-title">
      <h3 id="route-detail-title" className={styles.title}>
        Route {route.id} along the way
      </h3>
      <RiskStrip route={route} />
      {restPlan && <p className={styles.plan}>{restPlan}</p>}
      <StopList route={route} />
      <ScheduleComparison route={route} />
    </section>
  );
}
