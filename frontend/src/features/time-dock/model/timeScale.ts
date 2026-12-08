/** The slider's hours as moments, and the labels along its axis. */
import { LAST_HOUR } from "../../../state/timeStore";

export const HOUR_MS = 60 * 60 * 1000;
/** Axis labels every 6 hours: 9 ticks over the 48. */
export const TICK_HOURS = 6;

/** Hour 0 is the departure's hour (the API's heatmap starts there too). */
export function startOf(departure: string): number {
  return Math.floor(Date.parse(departure) / HOUR_MS) * HOUR_MS;
}

export const timeAt = (start: number, hour: number) => start + hour * HOUR_MS;

const formatter = (timeZone: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-US", { timeZone, ...options });

/** "Tue 3 PM" for each tick, in the zone the trip starts in. */
export function ticks(start: number, timeZone: string): { hour: number; label: string }[] {
  const format = formatter(timeZone, { weekday: "short", hour: "numeric" });
  return Array.from({ length: LAST_HOUR / TICK_HOURS + 1 }, (_, i) => {
    const hour = i * TICK_HOURS;
    return { hour, label: format.format(timeAt(start, hour)).replace(",", "") };
  });
}

/** "Tue, 3:00 PM CST, departure + 5 h". */
export function hourLabel(start: number, hour: number, timeZone: string): string {
  const when = formatter(timeZone, {
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(timeAt(start, hour));
  return hour === 0 ? `${when}, departure` : `${when}, departure + ${hour} h`;
}
