import { useState } from "react";
import type { FormEvent } from "react";
import { Plus } from "lucide-react";
import { Link } from "react-router-dom";
import { browserToday } from "../forecast-preview";
import { usePreviewJournal, validatePreviewPeriod } from "../preview-journal";
import type { PreviewPeriod } from "../preview-journal";
import { PageHeader, readableDay } from "../ui";

type Edit = { period: PreviewPeriod; mode: "add" | "edit" | "end" };

export function PreviewPeriodLog() {
  const { periods, savePeriods } = usePreviewJournal();
  const [edit, setEdit] = useState<Edit | null>(null);
  const today = browserToday();

  return <>
    <PageHeader title="Period log"
      description="Record when a period starts, then add its actual end date when it finishes."
      action={periods.length >= 3 && <button className="button primary" type="button" onClick={() => setEdit({
        mode: "add", period: { id: crypto.randomUUID(), start: today, end: "", ongoing: true },
      })}><Plus size={18} /> Log a period</button>} />
    {periods.length < 3 ? <section className="panel">
      <h2>Add your first three dates</h2>
      <p>After setup, your earlier periods appear here.</p>
      <Link className="button primary" to="/home">Enter start dates</Link>
    </section> : <>
      <section className="panel"><h2>Recorded periods</h2>
        <p>This log stays in this tab while you use Spot-On. It clears on refresh or sign-out.</p>
        <ul className="record-list">
          {[...periods].sort((a, b) => b.start.localeCompare(a.start)).map((period) => <li key={period.id}>
            <span>
              <strong>{readableDay(period.start, { year: "numeric" })}</strong>
              <small>{period.end ? `Ended ${readableDay(period.end, { year: "numeric" })}` :
                period.ongoing ? "Ongoing" : "End date unknown"}</small>
            </span>
            <div className="actions">
              <button type="button" className="button secondary" onClick={() => setEdit({ period, mode: "edit" })}>
                Edit
              </button>
              {period.ongoing && <button type="button" className="button secondary" onClick={() => setEdit({
                period, mode: "end",
              })}>Record end date</button>}
            </div>
          </li>)}
        </ul>
      </section>
      {edit && <PeriodEditor key={`${edit.mode}-${edit.period.id}`} edit={edit} periods={periods}
        onClose={() => setEdit(null)} onSave={(period) => {
          savePeriods([...periods.filter((entry) => entry.id !== period.id), period]);
          setEdit(null);
        }} />}
      <Link to="/home" className="button secondary">View forecast</Link>
    </>}
  </>;
}

function PeriodEditor({ edit, periods, onClose, onSave }: {
  edit: Edit; periods: PreviewPeriod[]; onClose: () => void; onSave: (period: PreviewPeriod) => void;
}) {
  const [start, setStart] = useState(edit.period.start);
  const [end, setEnd] = useState(edit.period.end);
  const [ongoing, setOngoing] = useState(edit.period.ongoing && edit.mode !== "end");
  const [error, setError] = useState<string | null>(null);
  const today = browserToday();
  const heading = edit.mode === "end" ? "Record the end date" : edit.mode === "edit" ? "Edit period" : "Log a period";

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const period = { id: edit.period.id, start, end, ongoing: !end && ongoing };
    const problem = validatePreviewPeriod(period, periods, today);
    if (problem) setError(problem);
    else onSave(period);
  }

  return <section className="panel" aria-labelledby="period-form-heading">
    <h2 id="period-form-heading">{heading}</h2>
    <form className="form-stack" onSubmit={save} autoComplete="off">
      <div className="field-grid">
        <label>Start date<input type="date" required max={today} value={start}
          readOnly={edit.mode === "end"} onChange={(event) => setStart(event.target.value)} /></label>
        <label>End date<input type="date" required={edit.mode === "end"} min={start || undefined}
          max={today} value={end} onChange={(event) => setEnd(event.target.value)} /></label>
      </div>
      {edit.mode !== "end" && !end && <label className="check"><input type="checkbox" checked={ongoing}
        onChange={(event) => setOngoing(event.target.checked)} />This period is ongoing</label>}
      {error && <p className="notice error" role="alert">{error}</p>}
      <div className="actions">
        <button type="submit" className="button primary">Save period</button>
        <button type="button" className="button secondary" onClick={onClose}>Cancel</button>
      </div>
    </form>
  </section>;
}
