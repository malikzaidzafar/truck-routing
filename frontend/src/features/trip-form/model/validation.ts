/** The trip form's values and the checks made before asking the API, which checks again. */
import type { Place, PrepareRequest } from "../../../api/types";
import { zonedToUtc } from "../../../lib/time";
import { type DriverValues, validateDriver } from "./driverHours";

/** Brief: "every 10 / 25 / 50 miles". Mirrors services/planning/trip.py. */
export const INTERVALS_MI = [10, 25, 50] as const;
export type IntervalMi = (typeof INTERVALS_MI)[number];
export const MAX_CARGO_LB = 50_000;
export const TRUCK_TARE_LB = 35_000;
const DEPARTURE_GRACE_MS = 15 * 60 * 1000;
const DEPARTURE_HORIZON_MS = 5 * 24 * 60 * 60 * 1000;

export interface TripValues {
  origin: Place | null;
  destination: Place | null;
  /** Wall-clock "YYYY-MM-DDTHH:mm" at the origin. */
  departure: string;
  cargoLb: string;
  intervalMi: IntervalMi;
  driver: DriverValues;
  /** A simulated scenario; any edit to the form turns it back into a live trip. */
  scenario: string | null;
}

export type Field = "origin" | "destination" | "departure" | "cargoLb" | "driver";
export type Errors = Partial<Record<Field, string>>;

/** The zone the departure is read in: the origin's, or the browser's until one is picked. */
export function departureZone(values: TripValues): string {
  return values.origin?.timezone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
}

export function validate(
  values: TripValues,
  now: Date,
): { errors: Errors; request: PrepareRequest | null } {
  const errors: Errors = {};
  if (!values.origin) errors.origin = "Pick a starting town from the list.";
  if (!values.destination) errors.destination = "Pick a destination town from the list.";
  if (
    values.origin &&
    values.destination &&
    values.origin.lat === values.destination.lat &&
    values.origin.lon === values.destination.lon
  ) {
    errors.destination = "Pick a destination other than the start.";
  }
  const departure = values.departure ? zonedToUtc(values.departure, departureZone(values)) : null;
  const lead = departure ? departure.getTime() - now.getTime() : NaN;
  if (!departure || Number.isNaN(lead)) errors.departure = "Enter a departure date and time.";
  else if (lead < -DEPARTURE_GRACE_MS)
    errors.departure = "Pick a departure that isn't in the past.";
  else if (lead > DEPARTURE_HORIZON_MS) errors.departure = "Pick a departure within 5 days.";
  const cargo = values.cargoLb.trim() === "" ? NaN : Number(values.cargoLb);
  if (!Number.isFinite(cargo) || cargo < 0 || cargo > MAX_CARGO_LB) {
    errors.cargoLb = `Enter a load from 0 to ${MAX_CARGO_LB.toLocaleString("en-US")} lb.`;
  }
  const { error: driverError, driver } = validateDriver(values.driver);
  if (driverError) errors.driver = driverError;
  if (Object.keys(errors).length || !values.origin || !values.destination || !departure) {
    return { errors, request: null };
  }
  const endpoint = ({ label, lat, lon }: Place) => ({ label, lat, lon });
  return {
    errors,
    request: {
      origin: endpoint(values.origin),
      destination: endpoint(values.destination),
      departure: departure.toISOString(),
      cargo_lb: cargo,
      interval_mi: values.intervalMi,
      ...(driver && { driver }),
      ...(values.scenario && { scenario: values.scenario }),
    },
  };
}
