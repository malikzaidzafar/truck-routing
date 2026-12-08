/** The driver's hours already used, checked before asking the API (services/planning/trip.py
 * checks again). Every box is optional; a blank one takes the smallest value that fits. */
import type { PrepareRequest } from "../../../api/types";

/** 49 CFR §395.3 limits, in hours. Mirrors services/domain/hos_rules.py. */
export const DRIVING_LIMIT_H = 11;
export const WINDOW_LIMIT_H = 14;
export const CYCLE_LIMIT_H = 70;

export interface DriverValues {
  drivenH: string;
  onDutyH: string;
  cycleH: string;
}

export type Driver = NonNullable<PrepareRequest["driver"]>;

export const FRESH_VALUES: DriverValues = { drivenH: "", onDutyH: "", cycleH: "" };

const read = (value: string) => (value.trim() === "" ? null : Number(value));

export function validateDriver(values: DriverValues): { error?: string; driver: Driver | null } {
  const driven = read(values.drivenH);
  const onDuty = read(values.onDutyH);
  const cycle = read(values.cycleH);
  if (driven === null && onDuty === null && cycle === null) return { driver: null };
  const checks: [number | null, number, string][] = [
    [driven, DRIVING_LIMIT_H, "Enter hours driven from 0 to 11."],
    [onDuty, WINDOW_LIMIT_H, "Enter hours on duty from 0 to 14."],
    [cycle, CYCLE_LIMIT_H, "Enter cycle hours from 0 to 70."],
  ];
  for (const [value, limit, message] of checks) {
    if (value !== null && !(value >= 0 && value <= limit)) return { error: message, driver: null };
  }
  const drivenH = driven ?? 0;
  const onDutyH = onDuty ?? drivenH;
  const cycleH = cycle ?? Math.max(onDutyH, drivenH);
  if (drivenH > onDutyH) {
    return { error: "Hours on duty include the hours driven.", driver: null };
  }
  if (onDutyH > cycleH) {
    return { error: "Cycle hours include today's hours on duty.", driver: null };
  }
  return { driver: { driven_h: drivenH, on_duty_h: onDutyH, cycle_h: cycleH } };
}
