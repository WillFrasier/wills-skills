// The demo data lives in March 2026, so by default the app runs on a fixed
// "studio time" inside that window. STUDIO_NOW overrides it (an ISO time, or
// "system" for the real clock). Tests pin it with setNow().

const DEFAULT_NOW = "2026-03-09T07:30:00Z";

let pinned: Date | null = null;

export function now(): Date {
  if (pinned) return new Date(pinned);
  const env = process.env.STUDIO_NOW;
  if (env === "system") return new Date();
  return new Date(env || DEFAULT_NOW);
}

export function setNow(iso: string | null): void {
  pinned = iso ? new Date(iso) : null;
}

export function today(): string {
  return now().toISOString().slice(0, 10);
}

export function addDays(day: string, n: number): string {
  const d = new Date(day + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** Monday of the week containing `day` (YYYY-MM-DD). */
export function weekStart(day: string): string {
  const d = new Date(day + "T00:00:00Z");
  const dow = (d.getUTCDay() + 6) % 7;
  return addDays(day, -dow);
}

export function hoursBetween(from: Date, to: Date): number {
  return (to.getTime() - from.getTime()) / 3_600_000;
}

const DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatDay(day: string): string {
  const d = new Date(day + "T00:00:00Z");
  return `${DAY_NAMES[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
}

export function formatTime(iso: string): string {
  return iso.slice(11, 16);
}

export function formatDateTime(iso: string): string {
  return `${formatDay(iso.slice(0, 10))}, ${formatTime(iso)}`;
}
