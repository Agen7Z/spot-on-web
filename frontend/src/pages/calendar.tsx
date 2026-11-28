import { useMutation, useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Droplet, PencilLine, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, refreshData } from "../api";
import { browserToday, previewForecast } from "../forecast-preview";
import { usePreviewJournal } from "../preview-journal";
import type { DailyLog, Dashboard, Page, Period } from "../types";
import { addDays, Empty, ErrorNotice, PageHeader, Pending, readableDay, submit } from "../ui";

function monthOf(day: string) { return `${day.slice(0, 7)}-01`; }

function moveMonth(day: string, step: number) {
  const date = new Date(`${day}T00:00:00Z`);
  date.setUTCMonth(date.getUTCMonth() + step);
  return date.toISOString().slice(0, 10);
}

export function CalendarPage({ readOnly = false }: { readOnly?: boolean }) {
  return readOnly ? <PreviewCalendar /> : <SavedCalendar />;
}

function SavedCalendar() {
  const current = useQuery({ queryKey: ["dashboard"], queryFn: ({ signal }) => api<Dashboard>("/dashboard", { signal }) });
  if (current.isPending) return <Pending />;
  if (current.error) return <ErrorNotice error={current.error} retry={() => void current.refetch()} />;
  return <Calendar today={current.data.local_date} windowStart={current.data.prediction.window_start}
    windowEnd={current.data.prediction.window_end} />;
}

function PreviewCalendar() {
  const { periods } = usePreviewJournal();
  const today = browserToday();
  if (periods.length === 0) return <>
    <PageHeader title="Calendar" description="Your recorded days and estimated windows at a glance." />
    <Empty title="Your calendar is empty" text="Enter three start dates to see your history and estimated window here." to="/home" />
  </>;
  const estimate = previewForecast(periods.map((period) => period.start), today);
  const records: Period[] = periods.map((period) => ({
    id: period.id, start_date: period.start, end_date: period.end || null, revision: 0,
    end_unknown: !period.end && !period.ongoing, history_gap: false,
    duration: period.end ? 1 + (Date.parse(period.end) - Date.parse(period.start)) / 86_400_000 : null,
  }));
  return <Calendar today={today} windowStart={estimate.kind === "estimate" ? estimate.first : null}
    windowEnd={estimate.kind === "estimate" ? estimate.last : null} previewPeriods={records} />;
}

function Calendar({ today, windowStart, windowEnd, previewPeriods }: {
  today: string; windowStart: string | null; windowEnd: string | null; previewPeriods?: Period[];
}) {
  const isPreview = previewPeriods !== undefined;
  const [month, setMonth] = useState(() => monthOf(today));
  const [selected, setSelected] = useState(today);
  const start = addDays(month, -new Date(`${month}T00:00:00Z`).getUTCDay());
  const end = addDays(start, 41);
  const query = `?start=${start}&end=${end}`;
  const periods = useQuery({ queryKey: ["periods", start, end], enabled: !isPreview,
    queryFn: ({ signal }) => api<Page<Period>>(`/periods${query}`, { signal }) });
  const logs = useQuery({ queryKey: ["daily", start, end], enabled: !isPreview,
    queryFn: ({ signal }) => api<Page<DailyLog>>(`/daily-logs${query}`, { signal }) });
  const records = previewPeriods
    ? previewPeriods.filter((period) => period.start_date <= end &&
        (period.end_date ?? (period.end_unknown ? period.start_date : today)) >= start)
      .sort((a, b) => b.start_date.localeCompare(a.start_date))
    : periods.data?.items ?? [];
  const isBleeding = (day: string) => records.some((period) =>
    day <= today && day >= period.start_date &&
    (period.end_unknown ? day === period.start_date : !period.end_date || day <= period.end_date));
  const isSpotting = (day: string) => !isPreview && logs.data?.items.some((log) => log.local_date === day && log.flow === "spotting");
  const isEstimated = (day: string) => windowStart && windowEnd && day >= windowStart && day <= windowEnd;
  const move = (step: number) => {
    const next = moveMonth(month, step);
    setMonth(next);
    setSelected(next);
  };

  return <>
    <PageHeader title="Calendar" description="Your recorded days and estimated windows at a glance."
      action={<Link className="button primary" to={isPreview ? "/log" : "/log?tab=period"}><Plus size={18} /> Period log</Link>} />
    <div className="panel calendar">
      <header className="card-heading"><h2>{readableDay(month, { month: "long", day: undefined, year: "numeric" })}</h2>
        <div className="actions"><button className="icon-button" aria-label="Previous month" onClick={() => move(-1)}><ChevronLeft /></button>
          <button className="icon-button" aria-label="Next month" onClick={() => move(1)}><ChevronRight /></button></div>
      </header>
      <ErrorNotice error={periods.error || logs.error} retry={() => { void periods.refetch(); void logs.refetch(); }} />
      <table className="calendar-grid" aria-label="Cycle calendar">
        <thead><tr>{["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((day) => <th key={day} scope="col">{day}</th>)}</tr></thead>
        <tbody>{Array.from({ length: 6 }, (_, week) => <tr key={week}>
          {Array.from({ length: 7 }, (_, dow) => {
            const day = addDays(start, week * 7 + dow);
            const bleeding = isBleeding(day);
            const spotting = isSpotting(day);
            const estimated = isEstimated(day);
            const states = [bleeding && "recorded bleeding", spotting && "spotting", estimated && "estimated window"].filter(Boolean);
            return <td key={day}><button type="button"
              className={`calendar-day ${monthOf(day) === month ? "" : "outside"} ${bleeding ? "bleeding" : ""} ${estimated ? "estimated" : ""} ${selected === day ? "selected" : ""}`}
              aria-label={[readableDay(day, { year: "numeric" }), ...states].join(", ")}
              aria-pressed={selected === day} aria-current={day === today ? "date" : undefined}
              onClick={() => setSelected(day)}>
              {Number(day.slice(-2))}
              <span className="day-marks" aria-hidden="true">{bleeding && "●"}{spotting && "◆"}{estimated && "○"}</span>
            </button></td>;
          })}
        </tr>)}</tbody>
      </table>
      <ul className="legend" aria-label="Legend"><li><span className="legend-bleeding">●</span> Recorded bleeding</li>{!isPreview && <li><span className="legend-spotting">◆</span> Spotting</li>}<li><span className="legend-estimate">○</span> Estimated window</li></ul>
      {!isPreview && (periods.isPending || logs.isPending) && <p className="caption" role="status">Loading records…</p>}
    </div>
    <section className="panel calendar-detail">
      <div className="card-heading"><h2>{readableDay(selected, { weekday: "long", year: "numeric" })}</h2>
        {!isPreview && selected <= today && <Link className="button secondary" to={`/log?date=${selected}`}>Open daily check-in</Link>}
      </div>
      <p>{[isBleeding(selected) && "Recorded bleeding", isSpotting(selected) && "Spotting", isEstimated(selected) && "Estimated window"].filter(Boolean).join(" · ") || "No calendar entries for this day."}</p>
    </section>
    <section className="panel"><h2>Periods in view</h2>
      {records.length ? <ul className="record-list">{records.map((period) =>
        <li key={period.id}><span><strong>{readableDay(period.start_date, { year: "numeric" })}</strong>
        <small>{period.end_date ? `Ended ${readableDay(period.end_date)} · ${period.duration} days` :
          period.end_unknown ? "End date unknown" : "Open episode"}</small></span>
          {!isPreview && <Link className="button secondary" to={`/log?tab=period&edit=${period.id}`}><PencilLine size={16} /> Edit</Link>}</li>)}</ul>
        : <p className="caption">No periods recorded in this calendar view.</p>}
    </section>
  </>;
}

export function PeriodForm({ today, periodId }: { today: string; periodId: string | null }) {
  const period = useQuery({ queryKey: ["period", periodId], enabled: periodId !== null,
    queryFn: ({ signal }) => api<Period>(`/periods/${periodId}`, { signal }) });
  if (periodId && period.isPending) return <Pending />;
  if (period.error) return <ErrorNotice error={period.error} retry={() => void period.refetch()} />;
  return <PeriodFields today={today} period={period.data} key={period.data?.id ?? "new"} />;
}

function PeriodFields({ today, period }: { today: string; period?: Period }) {
  const [confirmation, setConfirmation] = useState(false);
  const save = useMutation({
    mutationFn: (data: FormData) => api<Period>(period ? `/periods/${period.id}` : "/periods", {
      method: period ? "PATCH" : "POST",
      body: { start_date: data.get("start_date"), end_date: data.get("end_date") || null,
        end_unknown: !data.get("end_date") && data.has("end_unknown"),
        history_gap: data.has("history_gap"), revision: period?.revision },
    }),
    onSuccess: refreshData,
  });
  const remove = useMutation({
    mutationFn: () => api(`/periods/${period!.id}`, { method: "DELETE", headers: { "If-Match": String(period!.revision) } }),
    onSuccess: refreshData,
  });
  if (remove.isSuccess) return <Empty title="Period removed" text="Your estimate has been updated." to="/calendar" />;
  if (save.isSuccess) return <section className="panel"><h2>Period saved</h2><p role="status">Your calendar and estimate are up to date.</p>
    <div className="actions"><Link className="button primary" to="/calendar">View calendar</Link>
    <button className="button secondary" onClick={() => save.reset()}>{period ? "Edit again" : "Log another period"}</button></div>
  </section>;
  return <section className="panel"><h2><Droplet size={20} /> {period ? "Edit period" : "Record bleeding"}</h2>
    <p>Leave the end date blank for an ongoing period. For an earlier period, you can mark the end date unknown.</p>
    <form className="form-stack" onSubmit={submit((data) => save.mutate(data))}>
      <div className="field-grid">
        <label>Start date<input name="start_date" type="date" max={today} defaultValue={period?.start_date ?? today} required /></label>
        <label>End date <small>Optional</small><input name="end_date" type="date" max={today} defaultValue={period?.end_date ?? ""} /></label>
      </div>
      <label className="check"><input type="checkbox" name="end_unknown" defaultChecked={period?.end_unknown} /> End date unknown for an earlier period</label>
      <label className="check"><input type="checkbox" name="history_gap" defaultChecked={period?.history_gap} /> A period start may be missing before this one</label>
      <ErrorNotice error={save.error || remove.error} />
      <div className="actions"><button className="button primary" type="submit" disabled={save.isPending}>Save period</button>
        {period && <button className="button danger" type="button" onClick={() => setConfirmation(!confirmation)}><Trash2 size={17} /> Delete period</button>}</div>
      {confirmation && <div className="notice safety"><div><p>Remove this period from your journal?</p>
        <button className="button danger" type="button" disabled={remove.isPending} onClick={() => remove.mutate()}>Confirm deletion</button>
      </div></div>}
    </form>
  </section>;
}
