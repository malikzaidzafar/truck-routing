/** Numbers as a driver reads them: whole miles and pounds, one decimal for weather. */
import type { Checkpoint } from "../api/types";

const whole = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const tenth = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const hundredth = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export const miles = (value: number) => `${whole.format(value)} mi`;
export const wholeNumber = (value: number) => whole.format(value);
export const pounds = (value: number) => `${whole.format(value)} lb`;
export const riskAverage = (value: number) => hundredth.format(value);
export const riskMiles = (value: number) => tenth.format(value);

const or = (value: number | null, format: (v: number) => string) =>
  value === null ? "No data" : format(value);

/** Each weather value of a checkpoint, labelled, with Unknown spelled out. */
export function conditionsText(conditions: Checkpoint["conditions"]) {
  return {
    wind: or(conditions.wind_mph, (v) => `${whole.format(v)} mph`),
    gust: or(conditions.gust_mph, (v) => `${whole.format(v)} mph`),
    rain: or(conditions.rain_in_hr, (v) => `${hundredth.format(v)} in/hr`),
    snow: or(conditions.snow_in_hr, (v) => `${tenth.format(v)} in/hr`),
    temperature: or(conditions.temperature_f, (v) => `${whole.format(v)} °F`),
  };
}

const CONDITION_NAMES: Record<string, string> = { wind: "Wind", rain: "Rain", snow: "Snow" };

/** Why a checkpoint has its level, e.g. "Wind 41 mph with a load over 40,000 lb". */
export function causeText(cause: Checkpoint["causes"][number]): string {
  const name = CONDITION_NAMES[cause.condition] ?? cause.condition;
  const value =
    cause.condition === "wind"
      ? `${whole.format(cause.value)} mph`
      : `${cause.condition === "rain" ? hundredth.format(cause.value) : tenth.format(cause.value)} in/hr`;
  const load = cause.load_rule ? ` with a load over ${pounds(cause.load_rule.load_over_lb)}` : "";
  return `${name} ${value}${load}`;
}

export const ADVISORY_TEXT: Record<string, string> = {
  gusts: "Strong gusts",
  crosswind: "Strong crosswind for a high-sided trailer",
  freezing_precipitation: "Freezing rain or sleet possible",
  light_trailer: "Light trailer: more easily pushed by wind",
  low_confidence: "Forecast more than 36 hours ahead: less certain",
  parked_in_severe: "Parked in High or worse weather",
};

/** Why a checkpoint is above Low, then its advisories. At Low every condition ties, so
 * naming causes would only repeat the values. */
export function checkpointNotes(checkpoint: Checkpoint): string[] {
  const causes = checkpoint.level ? checkpoint.causes.map(causeText) : [];
  return [
    ...causes,
    ...checkpoint.advisories.map((advisory) => ADVISORY_TEXT[advisory] ?? advisory),
  ];
}

/** The hours-of-service stops in driver vocabulary. */
export const STOP_TEXT: Record<string, string> = {
  break_30: "30-minute break",
  fuel: "Fuel stop",
  rest_10: "Rest stop",
  restart_34: "34-hour restart",
};

/** The short label drawn inside a long stop on the time dock. */
export const STOP_SHORT: Record<string, string> = { rest_10: "Rest", restart_34: "Restart" };
