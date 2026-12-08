/** Times are UTC inside the app and shown in the local time of each place. */

const MINUTE_MS = 60_000;

function partsIn(timeZone: string, date: Date) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    hourCycle: "h23",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).formatToParts(date);
  const get = (type: string) => Number(parts.find((part) => part.type === type)?.value);
  return {
    year: get("year"),
    month: get("month"),
    day: get("day"),
    hour: get("hour"),
    minute: get("minute"),
  };
}

/** Minutes the zone is ahead of UTC at that instant. */
function offsetMinutes(timeZone: string, date: Date): number {
  const p = partsIn(timeZone, date);
  const asUtc = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute);
  return Math.round((asUtc - Math.floor(date.getTime() / MINUTE_MS) * MINUTE_MS) / MINUTE_MS);
}

/** A wall-clock "YYYY-MM-DDTHH:mm" in ``timeZone`` as a UTC instant. In the hour skipped
 * by a spring-forward change the clock time doesn't exist; it lands an hour later. */
export function zonedToUtc(local: string, timeZone: string): Date {
  const [date = "", time = ""] = local.split("T");
  const [year, month, day] = date.split("-").map(Number);
  const [hour, minute] = time.split(":").map(Number);
  const wall = Date.UTC(year ?? 0, (month ?? 1) - 1, day ?? 1, hour ?? 0, minute ?? 0);
  const first = offsetMinutes(timeZone, new Date(wall));
  const second = offsetMinutes(timeZone, new Date(wall - first * MINUTE_MS));
  const candidates = [first, second].map((offset) => new Date(wall - offset * MINUTE_MS));
  const exact = candidates.find((c) => utcToZoned(c, timeZone) === local.slice(0, 16));
  return exact ?? new Date(Math.max(...candidates.map((c) => c.getTime())));
}

/** The instant as "YYYY-MM-DDTHH:mm" on the wall clock in ``timeZone``. */
export function utcToZoned(instant: Date, timeZone: string): string {
  const p = partsIn(timeZone, instant);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${p.year}-${pad(p.month)}-${pad(p.day)}T${pad(p.hour)}:${pad(p.minute)}`;
}

/** "Tue, 3:05 PM CST": a moment in the local time of the place it happens. */
export function formatLocal(iso: string, timeZone: string): string {
  return new Intl.DateTimeFormat("en-US", {
    timeZone,
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(new Date(iso));
}

/** "15 h 20 min", "16 h", "45 min". */
export function formatDuration(seconds: number): string {
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${minutes} min`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}
