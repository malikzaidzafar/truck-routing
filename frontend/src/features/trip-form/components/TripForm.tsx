import { usePlan } from "../../../api/hooks/usePlan";
import { useTripStore } from "../../../state/tripStore";
import { useTripForm } from "../hooks/useTripForm";
import { departureZone } from "../model/validation";
import { AdvancedHos } from "./AdvancedHos";
import { DepartureField } from "./DepartureField";
import { ExampleTrips } from "./ExampleTrips";
import { IntervalField } from "./IntervalField";
import { LoadField } from "./LoadField";
import { PlaceInput } from "./PlaceInput";
import { ScenarioList } from "./ScenarioList";
import styles from "./TripForm.module.css";

/** The trip inputs. Hidden, not unmounted, while a plan is shown, so they keep their values. */
export function TripForm() {
  const form = useTripForm();
  const planning = usePlan().isFetching;
  const editing = useTripStore((state) => state.editing);
  const { values, errors, set } = form;
  return (
    <div hidden={!editing}>
      <form key={form.formKey} className={styles.form} noValidate onSubmit={form.onSubmit}>
        <PlaceInput
          id="origin"
          label="From"
          value={values.origin}
          onChange={(place) => set("origin", place)}
          error={errors.origin}
        />
        <PlaceInput
          id="destination"
          label="To"
          value={values.destination}
          onChange={(place) => set("destination", place)}
          error={errors.destination}
        />
        <DepartureField
          value={values.departure}
          timeZone={departureZone(values)}
          originChosen={values.origin !== null}
          onChange={(value) => set("departure", value)}
          error={errors.departure}
        />
        <LoadField
          value={values.cargoLb}
          onChange={(value) => set("cargoLb", value)}
          error={errors.cargoLb}
        />
        <IntervalField value={values.intervalMi} onChange={(value) => set("intervalMi", value)} />
        <AdvancedHos
          value={values.driver}
          onChange={(value) => set("driver", value)}
          error={errors.driver}
        />
        <button type="submit" className={styles.submit}>
          {planning ? "Planning trip" : "Plan trip"}
        </button>
      </form>
      <ExampleTrips onPick={form.planExample} />
      <ScenarioList onPick={form.planScenario} />
    </div>
  );
}
