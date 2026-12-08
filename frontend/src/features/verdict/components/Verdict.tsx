import type { Plan } from "../../../api/types";
import { RouteShield } from "../../../design/icons/RouteShield";
import { verdictText } from "../model/copy";
import { LaterDeparture } from "./LaterDeparture";
import styles from "./Verdict.module.css";
import { WhyThisRoute } from "./WhyThisRoute";

const PROVIDERS: Record<string, string> = {
  tomtom: "TomTom truck routing",
  osrm: "OSRM car routing at truck speeds",
  "osrm-recorded": "recorded OSRM car routes at truck speeds",
};
const SOURCES: Record<string, string> = {
  "open-meteo": "Open-Meteo hourly forecast",
  "open-meteo-server": "Open-Meteo hourly forecast",
  nws: "National Weather Service forecast",
  none: "no forecast",
  simulated: "simulated weather",
};

/** The answer first: which route to take, or why none. */
export function Verdict({ plan }: { plan: Plan }) {
  const { headline, detail } = verdictText(plan);
  const { recommended, order, why } = plan.ranking;
  return (
    <section className={styles.verdict} aria-labelledby="verdict-title">
      <div className={styles.sign} data-tone={recommended ? "go" : "stop"}>
        <h2 id="verdict-title" className={styles.headline}>
          {recommended && <RouteShield routeId={recommended} onSign />}
          {headline}
        </h2>
        <p className={styles.detail}>{detail}</p>
      </div>
      {plan.ranking.outcome === "all_blocked" && <LaterDeparture plan={plan} />}
      {why.length > 0 && <WhyThisRoute leader={order[0] ?? ""} why={why} />}
      <p className={styles.source}>
        Based on {PROVIDERS[plan.routing_provider] ?? plan.routing_provider} and the{" "}
        {SOURCES[plan.weather_source] ?? plan.weather_source} at each checkpoint&apos;s arrival
        time.
      </p>
    </section>
  );
}
