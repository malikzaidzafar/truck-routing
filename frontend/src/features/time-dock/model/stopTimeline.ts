/** The selected route's driving and stops placed on the slider's 48 hours, in percent. */
import type { Route } from "../../../api/types";
import { LAST_HOUR } from "../../../state/timeStore";
import { HOUR_MS } from "./timeScale";

export interface Span {
  left: number;
  width: number;
}

export interface StopSpan extends Span {
  activity: string;
  start: string;
  mile: number;
  timezone: string;
}

/** ``from``–``to`` as a share of the axis, clipped to it; null when wholly outside. */
function span(start: number, from: number, to: number): Span | null {
  const percent = (time: number) =>
    Math.min(Math.max(((time - start) / HOUR_MS / LAST_HOUR) * 100, 0), 100);
  const left = percent(from);
  const right = percent(to);
  return right > left ? { left, width: right - left } : null;
}

export function stopTimeline(route: Route, departure: string, start: number) {
  const stops: StopSpan[] = [];
  for (const stop of route.stops) {
    const placed = span(start, Date.parse(stop.start), Date.parse(stop.end));
    if (placed) stops.push({ ...placed, ...stop });
  }
  return { trip: span(start, Date.parse(departure), Date.parse(route.arrival)), stops };
}
