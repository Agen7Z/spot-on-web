import { addDays } from "./ui";

const DAY_MS = 86_400_000;

export type PreviewForecast =
  | { kind: "invalid"; message: string }
  | { kind: "uncertain"; intervals: [number, number] }
  | { kind: "estimate"; date: string; first: string; last: string; overdue: boolean; intervals: [number, number] };

export function previewForecast(starts: readonly [string, string, string], today: string): PreviewForecast {
  const sorted = [...starts].sort();
  const times = sorted.map((date) => Date.parse(`${date}T00:00:00Z`));
  if (times.some((time, index) => !Number.isFinite(time) ||
    new Date(time).toISOString().slice(0, 10) !== sorted[index] || sorted[index] > today)) {
    return { kind: "invalid", message: "Enter three valid start dates up to today." };
  }
  if (new Set(sorted).size !== 3) {
    return { kind: "invalid", message: "Enter a different start date for each period." };
  }

  const intervals: [number, number] = [(times[1] - times[0]) / DAY_MS, (times[2] - times[1]) / DAY_MS];
  const spread = Math.abs(intervals[1] - intervals[0]);
  if (spread > 25) return { kind: "uncertain", intervals };

  // With two intervals, the median is their mean and MAD is half their spread.
  // This is the limited-history branch of the server forecast.
  const offset = Math.round((intervals[0] + intervals[1]) / 2);
  const halfWidth = Math.max(7, Math.ceil(1.4826 * spread));
  const anchor = sorted[2];
  const last = addDays(anchor, offset + halfWidth);
  return {
    kind: "estimate", intervals, last, overdue: last < today,
    date: addDays(anchor, offset), first: addDays(anchor, Math.max(1, offset - halfWidth)),
  };
}

export function browserToday(now = new Date()): string {
  const year = String(now.getFullYear()).padStart(4, "0");
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}
