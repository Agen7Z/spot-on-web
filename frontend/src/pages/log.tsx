import { useMutation, useQuery } from "@tanstack/react-query";
import { ClipboardPlus } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, ApiError, refreshData } from "../api";
import type { DailyLog, Dashboard, Page, Period, Symptom, SymptomEntry } from "../types";
import { ErrorNotice, PageHeader, Pending, readableDay, SafetyNotice, submit } from "../ui";
import { PeriodForm } from "./calendar";

const flags = [
  ["sudden_severe_pain", "Sudden, severe pelvic pain"],
  ["faintness", "I feel faint or have fainted"],
  ["breathing_difficulty", "Severe difficulty breathing"],
  ["very_heavy_bleeding", "Very heavy or uncontrolled bleeding"],
  ["possible_pregnancy_with_pain", "Possible pregnancy with pelvic pain"],
  ["self_harm_thoughts", "Thoughts of harming myself"],
  ["persistent_or_disruptive", "Symptoms are worsening, recurring, or disrupt daily life"],
];

export function LogPage() {
  const query = useQuery({ queryKey: ["dashboard"], queryFn: ({ signal }) => api<Dashboard>("/dashboard", { signal }) });
  const [params, setParams] = useSearchParams();
  if (query.isPending) return <Pending />;
  if (query.error) return <ErrorNotice error={query.error} retry={() => void query.refetch()} />;
  const today = query.data.local_date;
  const mode = params.get("tab") === "period" ? "period" : "day";
  const candidate = params.get("date");
  const day = candidate && /^\d{4}-\d{2}-\d{2}$/.test(candidate) && candidate <= today ? candidate : today;
  return <>
    <PageHeader title="Log" description="Record bleeding or check in with how you feel." />
    <div className="switcher" aria-label="Log type">
      <Link aria-current={mode === "day" ? "page" : undefined} to={`/log?date=${day}`}>Daily check-in</Link>
      <Link aria-current={mode === "period" ? "page" : undefined} to="/log?tab=period">Period</Link>
    </div>
    {mode === "day" ? <>
      <div className="panel date-panel"><label>Check-in date<input aria-label="Check-in date" type="date" max={today} value={day}
        onChange={(event) => { if (event.target.value) setParams({ date: event.target.value }); }} /></label></div>
      <DailyForm day={day} />
    </> : <>
      <PeriodForm today={today} periodId={params.get("edit")} />
      <RecordedPeriods />
    </>}
  </>;
}

const PERIODS_PER_PAGE = 25;

function RecordedPeriods() {
  const [offset, setOffset] = useState(0);
  const periods = useQuery({
    queryKey: ["periods", "log", offset],
    queryFn: ({ signal }) => api<Page<Period>>(`/periods?limit=${PERIODS_PER_PAGE}&offset=${offset}`, { signal }),
  });
  const next = periods.data?.next_offset;

  return <section className="panel">
    <h2>Recorded periods</h2>
    {periods.isPending && <p role="status">Loading periods…</p>}
    <ErrorNotice error={periods.error} retry={() => void periods.refetch()} />
    {periods.data && (periods.data.items.length ? <ul className="record-list">
      {periods.data.items.map((period) => {
        const ongoing = !period.end_date && !period.end_unknown;
        return <li key={period.id}>
          <span>
            <strong>{readableDay(period.start_date, { year: "numeric" })}</strong>
            <small>{period.end_date ? `Ended ${readableDay(period.end_date, { year: "numeric" })}` :
              ongoing ? "Ongoing" : "End date unknown"}</small>
          </span>
          <Link className="button secondary" to={`/log?tab=period&edit=${period.id}`}>
            {ongoing ? "Record end date" : "Edit period"}
          </Link>
        </li>;
      })}
    </ul> : <p>No periods on this page.</p>)}
    <div className="actions">
      {offset > 0 && <button className="button secondary" type="button"
        onClick={() => setOffset(Math.max(0, offset - PERIODS_PER_PAGE))}>Newer periods</button>}
      {next != null && <button className="button secondary" type="button"
        onClick={() => setOffset(next)}>Older periods</button>}
    </div>
  </section>;
}

function DailyForm({ day }: { day: string }) {
  const catalog = useQuery({ queryKey: ["symptoms"], queryFn: ({ signal }) => api<Symptom[]>("/symptoms", { signal }) });
  const log = useQuery({ queryKey: ["daily", day], queryFn: async ({ signal }) => {
    try { return await api<DailyLog>(`/daily-logs/${day}`, { signal }); }
    catch (error) { if (error instanceof ApiError && error.status === 404) return null; throw error; }
  } });
  if (catalog.isPending || log.isPending) return <Pending />;
  if (catalog.error || log.error) return <ErrorNotice error={catalog.error || log.error} retry={() => { void log.refetch(); void catalog.refetch(); }} />;
  return <DailyFields day={day} catalog={catalog.data} log={log.data} key={day} />;
}

function DailyFields({ day, catalog, log }: { day: string; catalog: Symptom[]; log: DailyLog | null }) {
  const [selected, setSelected] = useState(() => log?.symptoms ?? []);
  const [noSymptoms, setNoSymptoms] = useState(() => log?.no_symptoms ?? false);
  const [confirmation, setConfirmation] = useState(false);
  const save = useMutation({
    mutationFn: (data: FormData) => api<DailyLog>(`/daily-logs/${day}`, { method: "PUT", body: {
      revision: log?.revision,
      flow: data.get("flow") || null, mood: data.get("mood") || null,
      sleep_hours: data.get("sleep_hours") === "" ? null : Number(data.get("sleep_hours")),
      notes: data.get("notes") || null, no_symptoms: noSymptoms,
      symptoms: selected, safety_flags: data.getAll("safety_flags"),
    } }),
    onSuccess: refreshData,
  });
  const remove = useMutation({
    mutationFn: () => api(`/daily-logs/${day}`, { method: "DELETE" }),
    onSuccess: async () => { setSelected([]); setNoSymptoms(false); setConfirmation(false); await refreshData(); },
  });

  function patch(slug: string, values: Partial<SymptomEntry>) {
    setSelected((items) => items.map((entry) => entry.slug === slug ? { ...entry, ...values } : entry));
  }

  const result = save.data ?? log;
  if (remove.isSuccess) return <section className="panel"><h2>Check-in removed</h2><p role="status">This date has no saved check-in.</p>
    <button className="button secondary" onClick={() => { save.reset(); remove.reset(); }}>Add a check-in</button></section>;
  return <>
    <SafetyNotice safety={result?.safety} />
    <section className="panel">
      <h2><ClipboardPlus size={20} /> Daily check-in</h2>
      <form className="form-stack" onSubmit={submit((data) => save.mutate(data))}>
        <div className="field-grid">
          <label><span id="checkin-flow-label">Flow</span><select name="flow" aria-labelledby="checkin-flow-label" defaultValue={log?.flow ?? ""}><option value="">Skip</option>
            <option value="none">None</option><option value="spotting">Spotting</option><option value="light">Light</option>
            <option value="medium">Medium</option><option value="heavy">Heavy</option></select></label>
          <label><span id="checkin-mood-label">Mood</span><select name="mood" aria-labelledby="checkin-mood-label" defaultValue={log?.mood ?? ""}><option value="">Skip</option><option value="steady">Steady</option>
            <option value="low">Low</option><option value="anxious">Anxious</option><option value="irritable">Irritable</option><option value="positive">Positive</option></select></label>
          <label>Sleep hours<input name="sleep_hours" type="number" min={0} max={24} step={0.25} defaultValue={log?.sleep_hours ?? ""} /></label>
        </div>
        <fieldset><legend>Symptoms</legend>
          <label className="check"><input type="checkbox" checked={noSymptoms} onChange={(event) => {
            setNoSymptoms(event.target.checked); if (event.target.checked) setSelected([]);
          }} /> No symptoms today</label>
          <div className="symptom-grid">{catalog.map((item) => {
            const entry = selected.find((symptom) => symptom.slug === item.slug);
            return <label className={`chip ${entry ? "chosen" : ""}`} key={item.slug}><input type="checkbox" disabled={noSymptoms}
              checked={!!entry} onChange={(event) => setSelected(event.target.checked
                ? [...selected, { slug: item.slug, severity: 4, duration_hours: null, qualifiers: [] }]
                : selected.filter((symptom) => symptom.slug !== item.slug))} />{item.name}</label>;
          })}</div>
        </fieldset>
        {selected.map((entry) => {
          const name = catalog.find((item) => item.slug === entry.slug)?.name ?? entry.slug;
          return <fieldset className="symptom-fields" key={entry.slug}><legend>{name}</legend>
            <div className="field-grid">
              <label>{name} severity<input type="number" value={entry.severity} min={1} max={10} required
                onChange={(event) => patch(entry.slug, { severity: Number(event.target.value) })} /></label>
              <label>Duration in hours<input type="number" value={entry.duration_hours ?? ""} min={1} max={8760}
                onChange={(event) => patch(entry.slug, { duration_hours: Number(event.target.value) || null })} /></label>
            </div>
            <div className="actions">{["sudden", "worsening", "recurring", "disruptive"].map((qualifier) => <label className="check" key={qualifier}>
              <input type="checkbox" checked={entry.qualifiers.includes(qualifier)} onChange={(event) =>
                patch(entry.slug, { qualifiers: event.target.checked ? [...entry.qualifiers, qualifier] :
                  entry.qualifiers.filter((item) => item !== qualifier) })} />{qualifier}
            </label>)}</div>
          </fieldset>;
        })}
        {!noSymptoms && <details open={Boolean(log?.safety_flags.length) || undefined}><summary>Any symptoms that need urgent attention?</summary>
          <div className="flag-list">{flags.map(([key, label]) => <label className="check" key={key}>
            <input type="checkbox" name="safety_flags" value={key} defaultChecked={log?.safety_flags.includes(key)} />{label}</label>)}</div>
        </details>}
        <label>Private notes <small>Optional</small><textarea name="notes" maxLength={2000} rows={3} defaultValue={log?.notes ?? ""} /></label>
        <ErrorNotice error={save.error || remove.error} />
        {save.isSuccess && <p className="notice success" role="status">Check-in saved.</p>}
        <div className="actions"><button className="button primary" type="submit" disabled={save.isPending}>Save check-in</button>
          {log && <button className="button danger" type="button" onClick={() => setConfirmation(!confirmation)}>Delete check-in</button>}
          {save.isSuccess && <Link to="/care" className="button secondary">View care</Link>}</div>
        {confirmation && <div className="notice safety"><div><p>Remove this check-in?</p>
          <button className="button danger" type="button" disabled={remove.isPending} onClick={() => remove.mutate()}>Confirm deletion</button>
        </div></div>}
      </form>
    </section>
  </>;
}
