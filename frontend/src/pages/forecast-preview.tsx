import { useState } from "react";
import type { FormEvent } from "react";
import { CalendarDays } from "lucide-react";
import { Link } from "react-router-dom";
import { browserToday, previewForecast } from "../forecast-preview";
import { usePreviewJournal } from "../preview-journal";
import { PageHeader, readableDay } from "../ui";

type Starts = [string, string, string];

export function ForecastPreviewPage() {
  const { periods, savePeriods } = usePreviewJournal();
  const [starts, setStarts] = useState<Starts>(["", "", ""]);
  const [error, setError] = useState<string | null>(null);
  const today = browserToday();
  const result = periods.length >= 3 ? previewForecast(periods.map((period) => period.start), today) : null;

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const forecast = previewForecast(starts, today);
    if (forecast.kind === "invalid") {
      setError(forecast.message);
      return;
    }
    savePeriods(starts.map((start) => ({ id: crypto.randomUUID(), start, end: "", ongoing: false })));
  }

  return <>
    <PageHeader title="Predict your next period"
      description={result ? "Your forecast updates when a start date changes in the log." :
        "Enter the first day of each of your last three periods to get started."}
      action={result && <Link className="button primary" to="/log">Open period log</Link>} />
    {!result && <section className="panel" aria-labelledby="starts-heading">
      <h2 id="starts-heading"><CalendarDays size={19} /> Previous period starts</h2>
      <p>Saving these dates fills your period log and shows your first estimate.</p>
      <form className="form-stack" onSubmit={save} autoComplete="off">
        <div className="field-grid">
          {["First start date", "Second start date", "Third start date"].map((label, index) =>
            <label key={label}>{label}<input type="date" required max={today} value={starts[index]}
              onChange={(event) => {
                const next: Starts = [...starts];
                next[index] = event.target.value;
                setStarts(next);
                setError(null);
              }} /></label>,
          )}
        </div>
        {error && <p className="notice error" role="alert">{error}</p>}
        <button className="button primary" type="submit">Save first three dates</button>
      </form>
    </section>}
    {result?.kind === "invalid" && <p className="notice error" role="alert">{result.message}</p>}
    {result && result.kind !== "invalid" && <section className="panel" aria-live="polite">
      <h2>{result.kind === "estimate" ? "Estimated next start" : "Timing uncertain"}</h2>
      {result.kind === "estimate" ? <>
        <p><strong>{readableDay(result.date, { month: "long", year: "numeric" })}</strong></p>
        <p>Estimated window {readableDay(result.first, { year: "numeric" })} to {readableDay(result.last, { year: "numeric" })}.</p>
        {result.overdue && <p>This window has passed. Add a more recent start in the period log if you have one.</p>}
        {result.intervals.length === 2 && <p>Limited history. Three starts provide two cycle intervals.</p>}
      </> : <p>The intervals differ widely. Check the dates for a missing period start.</p>}
      <p className="caption">Recorded intervals in days: {result.intervals.join(", ")}. The forecast is a calendar estimate.</p>
    </section>}
    <p className="caption">Your dates stay in this tab and clear on refresh or sign-out.</p>
    <p className="caption">Calendar, Care, and Insights show a separate sample journal.</p>
  </>;
}
