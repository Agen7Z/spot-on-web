import { describe, expect, it } from "vitest";
import { previewForecast } from "./forecast-preview";

describe("the browser forecast", () => {
  it("sorts three starts and uses the median of two intervals", () => {
    expect(previewForecast(["2026-03-25", "2026-01-28", "2026-02-25"], "2026-03-26")).toEqual({
      kind: "estimate", intervals: [28, 28], date: "2026-04-22", first: "2026-04-15",
      last: "2026-04-29", overdue: false,
    });
  });

  it("rejects duplicate, invalid, and future dates", () => {
    expect(previewForecast(["2026-01-01", "2026-01-01", "2026-02-01"], "2026-03-01").kind).toBe("invalid");
    expect(previewForecast(["2026-01-01", "2026-02-30", "2026-03-01"], "2026-03-01").kind).toBe("invalid");
    expect(previewForecast(["2026-01-01", "2026-02-01", "2026-03-02"], "2026-03-01").kind).toBe("invalid");
  });

  it("withholds a forecast when the intervals differ by more than 25 days", () => {
    expect(previewForecast(["2026-01-01", "2026-01-06", "2026-03-01"], "2026-03-02")).toEqual({
      kind: "uncertain", intervals: [5, 54],
    });
  });

  it("marks an elapsed window without inventing later period starts", () => {
    expect(previewForecast(["2026-01-01", "2026-01-29", "2026-02-26"], "2026-05-01"))
      .toMatchObject({ kind: "estimate", date: "2026-03-26", overdue: true });
  });
});
