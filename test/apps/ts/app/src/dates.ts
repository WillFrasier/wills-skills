const DAY = 24 * 60 * 60 * 1000;

function pad(n: number): string {
  return String(n).padStart(2, "0");
}

export function formatDate(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth())}-${pad(d.getDate())}`;
}

// Skips Saturdays and Sundays.
export function deliveryEstimate(from: Date, businessDays = 3): Date {
  const d = new Date(from.getTime());
  let left = businessDays;
  while (left > 0) {
    d.setDate(d.getDate() + 1);
    const day = d.getDay();
    if (day !== 0 && day !== 6) left--;
  }
  return d;
}

export function isNewRelease(published: string, now: Date = new Date()): boolean {
  return now.getTime() - new Date(published).getTime() < 90 * DAY;
}
