import { validatePreviewPeriod } from "./preview-journal";
import type { PreviewPeriod } from "./preview-journal";

const format = "spot-on-period-log";
const maxBytes = 1024 * 1024;

export function downloadPreviewLog(periods: PreviewPeriod[]) {
  const data = periods.map(({ start, end, ongoing }) => ({ start, end, ongoing }));
  const file = new Blob([JSON.stringify({ format, version: 1, periods: data }, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = "spot-on-period-log.json";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function isObject(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

export async function readPreviewLog(file: File, today: string): Promise<PreviewPeriod[]> {
  if (file.size > maxBytes) throw new Error("Choose a Spot-On log file smaller than 1 MB.");
  let data: unknown;
  try {
    data = JSON.parse(await file.text());
  } catch {
    throw new Error("Choose a valid Spot-On period log file.");
  }
  if (!isObject(data) || data.format !== format || data.version !== 1 ||
    !Array.isArray(data.periods) || data.periods.length < 3) {
    throw new Error("Choose a Spot-On period log with at least three entries.");
  }
  const periods: PreviewPeriod[] = data.periods.map((entry: unknown) => {
    if (!isObject(entry) || typeof entry.start !== "string" || typeof entry.end !== "string" ||
      typeof entry.ongoing !== "boolean" || (entry.ongoing && entry.end)) {
      throw new Error("The log contains an invalid period entry.");
    }
    return { id: crypto.randomUUID(), start: entry.start, end: entry.end, ongoing: entry.ongoing };
  });
  periods.sort((a, b) => a.start.localeCompare(b.start));
  periods.forEach((period, index) => {
    const error = validatePreviewPeriod(period, periods.slice(Math.max(0, index - 1), index), today);
    if (error) throw new Error(error);
  });
  return periods;
}
