import { addDays } from "./ui";

const DAY_MS = 86_400_000;

export type PreviewForecast =
  | { kind: "invalid"; message: string }
  | { kind: "uncertain"; intervals: number[] }
  | { kind: "estimate"; date: string; first: string; last: string; overdue: boolean; intervals: number[] };

export function isRecordedDay(date: string, today: string): boolean {
  const time = Date.parse(`${date}T00:00:00Z`);
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === date && date <= today;
}

function median(values: number[]) {
  const sorted = [...values].sort((a, b) => a - b);
  return (sorted[Math.floor((sorted.length - 1) / 2)] + sorted[Math.floor(sorted.length / 2)]) / 2;
}

export function previewForecast(starts: readonly string[], today: string): PreviewForecast {
  const sorted = [...starts].sort();
  if (sorted.length < 3 || sorted.some((date) => !isRecordedDay(date, today))) {
    return { kind: "invalid", message: "Enter at least three valid start dates up to today." };
  }
  if (new Set(sorted).size !== sorted.length) {
    return { kind: "invalid", message: "Enter a different start date for each period." };
  }

  const times = sorted.slice(-7).map((date) => Date.parse(`${date}T00:00:00Z`));
  const intervals = times.slice(1).map((time, index) => (time - times[index]) / DAY_MS);
  const spread = Math.max(...intervals) - Math.min(...intervals);
  if (spread > 25) return { kind: "uncertain", intervals };

  // Mirror the server estimate for consecutive logged starts.
  const middle = median(intervals);
  const count = intervals.length;
  const center = count >= 3 && spread <= 9
    ? intervals.reduce((sum, value, index) => sum + (index + 1) * value, 0) / (count * (count + 1) / 2)
    : middle;
  const deviation = median(intervals.map((interval) => Math.abs(interval - middle)));
  const offset = Math.round(center);
  const halfWidth = Math.max(
    count <= 2 ? 7 : 2,
    Math.ceil(2 * 1.4826 * deviation),
    spread > 9 ? Math.ceil(spread / 2) : 0,
  );
  const anchor = sorted[sorted.length - 1];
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
