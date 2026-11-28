import { useState } from "react";
import type { FormEvent } from "react";
import { CalendarDays, Check, ClipboardList, LockKeyhole } from "lucide-react";
import { Link } from "react-router-dom";
import { browserToday, previewForecast } from "../forecast-preview";
import { usePreviewJournal } from "../preview-journal";
import { readPreviewLog } from "../preview-journal-file";
import { PageHeader, readableDay } from "../ui";

type Starts = [string, string, string];

export function ForecastPreviewPage() {
  const { periods, savePeriods } = usePreviewJournal();
  const [starts, setStarts] = useState<Starts>(["", "", ""]);
  const [error, setError] = useState<string | null>(null);
  const [restoreError, setRestoreError] = useState<string | null>(null);
  const [restoring, setRestoring] = useState(false);
  const today = browserToday();
  const filled = starts.filter(Boolean).length;
  const result = periods.length >= 3 ? previewForecast(periods.map((period) => period.start), today) : null;

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (restoring) return;
    const forecast = previewForecast(starts, today);
    if (forecast.kind === "invalid") {
      setError(forecast.message);
      return;
    }
    savePeriods(starts.map((start) => ({ id: crypto.randomUUID(), start, end: "", ongoing: false })));
  }

  async function restore(file: File) {
    setRestoreError(null);
    setRestoring(true);
    try {
      savePeriods(await readPreviewLog(file, browserToday()));
    } catch (error) {
      setRestoreError(error instanceof Error ? error.message : "The period log could not be opened.");
    } finally {
      setRestoring(false);
    }
  }

  return <>
    <PageHeader title="Predict your next period"
      description={result ? "Your forecast updates when a start date changes in the log." :
        "Enter the first day of each of your last three periods to get started."}
      action={result && <Link className="button primary" to="/log"><ClipboardList size={18} /> Open period log</Link>} />
    {!result && <div className="setup-grid"><section className="panel setup-form" aria-labelledby="starts-heading">
      <h2 id="starts-heading"><CalendarDays size={19} /> Previous period starts</h2>
      <p>Enter the day bleeding began for each period.</p>
      <form className="form-stack" onSubmit={save} autoComplete="off">
        <div className="setup-date-list">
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
        <div className="actions setup-actions">
          <button className="button primary" type="submit" disabled={restoring}>Save first three dates</button>
          <span className="caption" aria-live="polite">{filled} of 3 dates entered</span>
        </div>
      </form>
    </section><aside className="panel setup-summary">
      <h2>With three start dates</h2>
      <ul>
        <li><Check size={17} /> See the two intervals between them.</li>
        <li><Check size={17} /> Get an estimated date window.</li>
        <li><Check size={17} /> Find the dates in your period log.</li>
      </ul>
      <div className="privacy-note"><LockKeyhole size={18} /><p>Dates stay in this tab and clear on refresh or sign-out.</p></div>
      <details className="period-file"><summary>Restore a downloaded log</summary>
        <label>Spot-On period log file<input type="file" accept=".json,application/json" disabled={restoring}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (file) void restore(file);
          }} /></label>
        {restoring && <p role="status">Reading your log…</p>}
        {restoreError && <p className="notice error" role="alert">{restoreError}</p>}
      </details>
    </aside></div>}
    {result?.kind === "invalid" && <p className="notice error" role="alert">{result.message}</p>}
    {result && result.kind !== "invalid" && <div className="preview-result" aria-live="polite">
      <section className="panel preview-estimate">
        <h2><CalendarDays size={19} /> {result.kind === "estimate" ? "Estimated next start" : "Timing uncertain"}</h2>
        {result.kind === "estimate" ? <>
          <p className="preview-estimate-date"><time dateTime={result.date}>{readableDay(result.date, { month: "long", year: "numeric" })}</time></p>
          <p>Estimated window {readableDay(result.first, { year: "numeric" })} to {readableDay(result.last, { year: "numeric" })}.</p>
          {result.overdue && <p>This window has passed. If you have a more recent start, add it in the log.</p>}
        </> : <p>The intervals differ widely. Check the dates for a missing period start.</p>}
        <Link className="button secondary" to="/calendar">Open calendar</Link>
      </section>
      <section className="panel preview-basis"><h2>Behind your forecast</h2>
        <p>{result.intervals.length === 2 ? "Limited history · 2 recorded intervals" : `${result.intervals.length} recent recorded intervals`}</p>
        <ul className="interval-list" aria-label="Recorded intervals">
          {result.intervals.map((days, index) => <li key={index}><strong>{days}</strong> days</li>)}
        </ul>
        <p>Forecast windows can change as you log more starts.</p>
        <Link to="/insights">Explore your intervals</Link>
      </section>
    </div>}
    {result && <p className="caption">Your dates stay in this tab and clear on refresh or sign-out.</p>}
  </>;
}
