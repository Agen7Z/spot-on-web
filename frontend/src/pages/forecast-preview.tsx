import { useState } from "react";
import type { FormEvent } from "react";
import { CalendarDays } from "lucide-react";
import { browserToday, previewForecast } from "../forecast-preview";
import type { PreviewForecast } from "../forecast-preview";
import { PageHeader, readableDay } from "../ui";

type Starts = [string, string, string];

export function ForecastPreviewPage() {
  const [starts, setStarts] = useState<Starts>(["", "", ""]);
  const [result, setResult] = useState<PreviewForecast | null>(null);
  const today = browserToday();

  function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setResult(previewForecast(starts, today));
  }

  return <>
    <PageHeader title="Predict your next period"
      description="Enter the first day of each of your last three periods." />
    <section className="panel" aria-labelledby="starts-heading">
      <h2 id="starts-heading"><CalendarDays size={19} /> Previous period starts</h2>
      <p>Your dates stay on this page and clear when you refresh or leave it.</p>
      <form className="form-stack" onSubmit={calculate} autoComplete="off">
        <div className="field-grid">
          {["First start date", "Second start date", "Third start date"].map((label, index) =>
            <label key={label}>{label}<input type="date" required max={today} value={starts[index]}
              onChange={(event) => {
                const next: Starts = [...starts];
                next[index] = event.target.value;
                setStarts(next);
                setResult(null);
              }} /></label>,
          )}
        </div>
        {result?.kind === "invalid" && <p className="notice error" role="alert">{result.message}</p>}
        <button className="button primary" type="submit">Calculate next period</button>
      </form>
    </section>
    {result && result.kind !== "invalid" && <section className="panel" aria-live="polite">
      <h2>{result.kind === "estimate" ? "Estimated next start" : "Timing uncertain"}</h2>
      {result.kind === "estimate" ? <>
        <p><strong>{readableDay(result.date, { month: "long", year: "numeric" })}</strong></p>
        <p>Estimated window {readableDay(result.first, { year: "numeric" })} to {readableDay(result.last, { year: "numeric" })}.</p>
        <p>{result.overdue ? "This window has passed. Update your dates if you have a more recent period start." :
          "Limited history. Three starts provide two cycle intervals."}</p>
      </> : <p>The intervals differ widely. Check the dates for a missing period start.</p>}
      <p className="caption">Recorded intervals were {result.intervals.join(" and ")} days. The forecast is a calendar estimate.</p>
    </section>}
    <p className="caption">Calendar, Care, and Insights show a separate sample journal.</p>
  </>;
}
