import { type FormEvent, useState } from "react";

import type { Scenario } from "../../../api/types";
import { utcToZoned } from "../../../lib/time";
import { useSelection } from "../../../state/selectionStore";
import { useTimeStore } from "../../../state/timeStore";
import { useTripStore } from "../../../state/tripStore";
import { FRESH_VALUES } from "../model/driverHours";
import type { ExampleTrip } from "../model/examples";
import { tripToSearch } from "../model/tripUrl";
import {
  departureZone,
  type Errors,
  type IntervalMi,
  type TripValues,
  validate,
} from "../model/validation";
import { useSharedTrip } from "./useSharedTrip";

const HOUR_MS = 60 * 60 * 1000;

/** The next full hour on the wall clock in ``timeZone``. */
function nextHour(timeZone: string): string {
  return utcToZoned(new Date(Math.ceil(Date.now() / HOUR_MS) * HOUR_MS), timeZone);
}

function initial(): TripValues {
  const values: TripValues = {
    origin: null,
    destination: null,
    departure: "",
    cargoLb: "",
    intervalMi: 25,
    driver: FRESH_VALUES,
    scenario: null,
  };
  return { ...values, departure: nextHour(departureZone(values)) };
}

/** The trip form's values; submitting checks them and plans the trip. */
export function useTripForm() {
  const submit = useTripStore((state) => state.submit);
  const select = useSelection((state) => state.select);
  const [values, setValues] = useState(initial);
  const [errors, setErrors] = useState<Errors>({});
  // Remounts the fields when an example replaces what was typed.
  const [formKey, setFormKey] = useState(0);

  const send = (next: TripValues) => {
    const result = validate(next, new Date());
    setErrors(result.errors);
    if (!result.request) return;
    select(null);
    useTimeStore.setState({ hour: 0, playing: false });
    submit(result.request, departureZone(next));
    // The address bar always holds the trip on screen, ready to share.
    window.history.replaceState(null, "", `?${tripToSearch(next, result.request)}`);
  };
  // Fills the form with a whole trip, remounting the fields, and plans it.
  const plan = (next: TripValues) => {
    setValues(next);
    setFormKey((key) => key + 1);
    send(next);
  };
  const planScenario = (scenario: Scenario) =>
    plan({
      ...values,
      origin: scenario.origin,
      destination: scenario.destination,
      cargoLb: String(scenario.cargo_lb),
      intervalMi: scenario.interval_mi as IntervalMi,
      departure: utcToZoned(new Date(scenario.departure), scenario.origin.timezone),
      driver: FRESH_VALUES,
      scenario: scenario.id,
    });
  useSharedTrip(values, plan, planScenario);

  return {
    values,
    errors,
    formKey,
    set: <K extends keyof TripValues>(key: K, value: TripValues[K]) =>
      setValues((current) => ({ ...current, scenario: null, [key]: value })),
    onSubmit: (event: FormEvent) => {
      event.preventDefault();
      send(values);
    },
    planExample: (example: ExampleTrip) =>
      plan({
        ...values,
        origin: example.origin,
        destination: example.destination,
        cargoLb: String(example.cargoLb),
        departure: nextHour(example.origin.timezone),
        scenario: null,
      }),
    planScenario,
  };
}
