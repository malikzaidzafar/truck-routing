import { usePlan } from "../../../api/hooks/usePlan";
import { ShortcutList } from "../../../app/shortcuts/ShortcutList";
import { selectedRoute, useSelection } from "../../../state/selectionStore";
import { useTripStore } from "../../../state/tripStore";
import { RouteComparison } from "../../compare/components/RouteComparison";
import { RouteDetail } from "../../compare/components/RouteDetail";
import { CheckpointTable } from "../../table/components/CheckpointTable";
import { TripSummary } from "../../trip-form/components/TripSummary";
import { Verdict } from "../../verdict/components/Verdict";
import { Notices } from "./Notices";
import { PlanStatus } from "./PlanStatus";
import styles from "./Status.module.css";

/** Everything about the planned trip, under the form. */
export function PlanSection() {
  const plan = usePlan();
  const editing = useTripStore((state) => state.editing);
  const routeId = useSelection((state) => state.routeId);
  if (!plan.data && !plan.isFetching && !plan.error) return null;
  const ready = plan.data && !plan.isFetching ? plan.data : undefined;
  return (
    <section className={styles.plan} aria-label="Plan">
      {!editing && <TripSummary />}
      <PlanStatus fetching={plan.isFetching} error={plan.error} plan={ready} />
      {ready && (
        <>
          <Verdict plan={ready} />
          <Notices notices={ready.notices} />
          <RouteComparison plan={ready} />
          <RouteDetail route={selectedRoute(ready, routeId)} />
          <CheckpointTable route={selectedRoute(ready, routeId)} />
          <ShortcutList />
        </>
      )}
    </section>
  );
}
