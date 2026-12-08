/** A trip as a link: the form's values in the query string, so a plan can be shared and
 * planned again when the link opens. A scenario link carries only its id, because its
 * departure moves to the next morning every day. Links are untrusted input: anything that
 * doesn't parse is dropped, and the form and the API check the rest as if typed. */
import type { Place, PrepareRequest } from "../../../api/types";
import { utcToZoned } from "../../../lib/time";
import { FRESH_VALUES } from "./driverHours";
import { type IntervalMi, INTERVALS_MI, type TripValues } from "./validation";

export type SharedTrip = { scenario: string } | { values: TripValues } | null;

const DRIVER_PARAMS = { drivenH: "driven", onDutyH: "duty", cycleH: "cycle" } as const;

const placeParam = ({ lat, lon, timezone, label }: Place) => [lat, lon, timezone, label].join(",");

const number = (text: string | undefined) => (text?.trim() ? Number(text) : NaN);

function isTimeZone(name: string): boolean {
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: name });
    return name !== "";
  } catch {
    return false;
  }
}

function readPlace(text: string | null): Place | null {
  const [lat, lon, timezone = "", ...label] = (text ?? "").split(",");
  const place = { lat: number(lat), lon: number(lon), timezone, label: label.join(",").trim() };
  const valid =
    Math.abs(place.lat) <= 90 &&
    Math.abs(place.lon) <= 180 &&
    isTimeZone(timezone) &&
    !!place.label;
  return valid ? place : null;
}

/** The query string for a trip about to be planned. */
export function tripToSearch(values: TripValues, request: PrepareRequest): string {
  if (values.scenario) return new URLSearchParams({ scenario: values.scenario }).toString();
  if (!values.origin || !values.destination) return "";
  const params = new URLSearchParams({
    from: placeParam(values.origin),
    to: placeParam(values.destination),
    leave: request.departure,
    load: String(request.cargo_lb),
    every: String(request.interval_mi),
  });
  for (const [key, param] of Object.entries(DRIVER_PARAMS)) {
    const hours = values.driver[key as keyof typeof DRIVER_PARAMS].trim();
    if (hours) params.set(param, hours);
  }
  return params.toString();
}

/** The trip a link carries, filled into ``base``, or null when it carries none. */
export function tripFromSearch(search: string, base: TripValues): SharedTrip {
  const params = new URLSearchParams(search);
  const scenario = params.get("scenario");
  if (scenario) return { scenario };
  const origin = readPlace(params.get("from"));
  const destination = readPlace(params.get("to"));
  if (!origin || !destination) return null;
  const leave = new Date(params.get("leave") ?? "");
  const every = Number(params.get("every"));
  const driver = { ...FRESH_VALUES };
  for (const [key, param] of Object.entries(DRIVER_PARAMS))
    driver[key as keyof typeof DRIVER_PARAMS] = params.get(param) ?? "";
  return {
    values: {
      ...base,
      origin,
      destination,
      departure: Number.isNaN(leave.getTime()) ? "" : utcToZoned(leave, origin.timezone),
      cargoLb: params.get("load") ?? "",
      intervalMi: INTERVALS_MI.includes(every as IntervalMi)
        ? (every as IntervalMi)
        : base.intervalMi,
      driver,
      scenario: null,
    },
  };
}
