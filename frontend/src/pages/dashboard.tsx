import { useMutation, useQuery } from "@tanstack/react-query";
import { CalendarDays, CloudSun, Heart, Plus, Sparkles, ThumbsDown, ThumbsUp, TrendingUp } from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { usePreviewJournal } from "../preview-journal";
import type { Care, CareItem, Dashboard, History, Insights, Page } from "../types";
import { Empty, ErrorNotice, PageHeader, Pending, readableDay, SafetyNotice, titleCase } from "../ui";

const CycleChart = lazy(() => import("./cycle-chart"));

function useDashboard() {
  return useQuery({ queryKey: ["dashboard"], queryFn: ({ signal }) => api<Dashboard>("/dashboard", { signal }) });
}

export function DashboardPage() {
  const query = useDashboard();
  if (query.isPending) return <Pending />;
  if (query.error) return <ErrorNotice error={query.error} retry={() => void query.refetch()} />;
  const { local_date, prediction, phase, care, checkin } = query.data;
  const days = prediction.predicted_start ? Math.round(
    (Date.parse(prediction.predicted_start) - Date.parse(local_date)) / 86_400_000,
  ) : null;
  return <>
    <PageHeader title="Your cycle at a glance" description={readableDay(local_date, { weekday: "long", month: "long", year: "numeric" })}
      action={<Link className="button primary" to="/log"><Plus size={18} /> Log today</Link>} />
    <SafetyNotice safety={care.safety} />
    <div className="dashboard-grid">
      <section className="panel forecast">
        <div className="forecast-copy">
          <p className="eyebrow"><CalendarDays size={17} /> Next period estimate</p>
          <h2>{prediction.predicted_start ? readableDay(prediction.predicted_start, { month: "long" }) : "Timing uncertain"}</h2>
          {prediction.window_start && prediction.window_end && <p className="forecast-window">
            Window {readableDay(prediction.window_start)} to {readableDay(prediction.window_end)}
          </p>}
          <p>{prediction.explanation}</p>
          {prediction.overdue && <p className="forecast-window">This window has passed. Review your recorded starts.</p>}
          {prediction.method && <p className="caption">{titleCase(prediction.uncertainty)} · {titleCase(prediction.method)} · {prediction.algorithm_version}</p>}
          <Link className="button secondary" to="/calendar">Open calendar</Link>
        </div>
        <div className="cycle-dial" aria-hidden="true"><div>
          {days !== null && days >= 0 ? <><strong>{days}</strong><small>days to estimate</small></> :
            <><CalendarDays size={28} /><small>{prediction.overdue ? "Window passed" : "Estimate pending"}</small></>}
        </div></div>
      </section>
      <section className="panel phase"><div className="feature-icon lavender"><CloudSun size={23} /></div>
        <p className="eyebrow">Current phase</p><h2>{titleCase(phase.phase)}</h2>
        <p><strong>{titleCase(phase.basis)}</strong> · {phase.explanation}</p>
        <Link to="/care">Explore the phase guide</Link>
      </section>
      <section className="panel"><div className="feature-icon rose"><Heart size={22} /></div>
        <h2>Today’s check-in</h2>
        <p>{checkin ? checkin.no_symptoms ? "You recorded a check-in with no symptoms." : "You have a saved check-in for today." :
          "Take a moment to notice how you’re feeling."}</p>
        <Link className="button secondary" to="/log">{checkin ? "Edit check-in" : "Start check-in"}</Link>
      </section>
      <section className="panel"><div className="feature-icon sage"><TrendingUp size={22} /></div>
        <h2>Recorded history</h2>
        <p>{prediction.history_count ? `${prediction.history_count} completed intervals in the forecast.` : "Log period starts to build your history."}</p>
        <Link className="button secondary" to="/insights">See insights</Link>
      </section>
    </div>
    {!care.safety && care.items.length > 0 && <section>
      <div className="card-heading"><h2>Care for today</h2><Link to="/care">All suggestions</Link></div>
      <div className="card-grid">{care.items.slice(0, 2).map((item) => <CareCard key={item.id} item={item} />)}</div>
    </section>}
  </>;
}

const phases = ["menstrual", "follicular", "ovulatory", "luteal"] as const;

export function CarePage({ readOnly = false }: { readOnly?: boolean }) {
  const [phase, setPhase] = useState<string | null>(null);
  const query = useQuery({ queryKey: ["care", phase], queryFn: ({ signal }) =>
    api<Care>(phase ? `/recommendations/phases/${phase}` : "/recommendations/today", { signal }) });
  return <>
    <PageHeader title="Care" description="General wellness ideas and an educational guide to cycle phases." />
    <SafetyNotice safety={query.data?.safety} />
    <div className="switcher phase-tabs" aria-label="Care views">
      <button aria-pressed={!phase} onClick={() => setPhase(null)}>Today</button>
      {phases.map((name) => <button key={name} aria-pressed={phase === name} onClick={() => setPhase(name)}>{titleCase(name)}</button>)}
    </div>
    {query.isPending && <Pending />}
    <ErrorNotice error={query.error} retry={() => void query.refetch()} />
    {query.data?.guide && <section className="panel"><h2>{titleCase(query.data.phase)} phase guide</h2>
      <p>{query.data.guide}</p><p className="caption">Calendar phase estimates cannot confirm ovulation. Menstruation overlaps with the follicular phase.</p>
    </section>}
    {query.data && !query.data.safety && <>
      <p className="caption">Wellness suggestions are for the academic demo. Seek a healthcare assessment if symptoms are severe, worsening, or affect daily life.</p>
      {query.data.items.length ? <div className="card-grid">{query.data.items.map((item) => <CareCard key={item.id} item={item} readOnly={readOnly} />)}</div> :
        <Empty title="No suggestions available" text="Check-in details and your preferences help tailor this view." to={readOnly ? undefined : "/log"} />}
    </>}
  </>;
}

function CareCard({ item, readOnly = false }: { item: CareItem; readOnly?: boolean }) {
  const feedback = useMutation({ mutationFn: (helpful: boolean) => api("/recommendations/feedback", {
    method: "POST", body: { content_id: item.id, helpful },
  }) });
  return <article className="panel care-card">
    <p className="eyebrow"><Sparkles size={15} />{titleCase(item.category)}</p><h3>{item.title}</h3><p>{item.body}</p>
    {item.precaution && <p className="precaution">{item.precaution}</p>}
    <p className="caption">{item.reason} · {item.review_status === "draft" ? "Demo draft" : titleCase(item.review_status)}</p>
    <div className="care-footer">
      <a href={item.source_url} target="_blank" rel="noreferrer">Read source</a>
      {!readOnly && <div className="actions"><button className="icon-button" aria-label={`Helpful: ${item.title}`}
        aria-pressed={feedback.isSuccess && feedback.variables === true} onClick={() => feedback.mutate(true)}><ThumbsUp size={16} /></button>
        <button className="icon-button" aria-label={`Not helpful: ${item.title}`}
          aria-pressed={feedback.isSuccess && feedback.variables === false} onClick={() => feedback.mutate(false)}><ThumbsDown size={16} /></button></div>}
    </div>
    <ErrorNotice error={feedback.error} />
  </article>;
}

const number = (value: number | null, digits = 1) => value === null ? "—" : Intl.NumberFormat("en", { maximumFractionDigits: digits }).format(value);

export function InsightsPage({ preview = false }: { preview?: boolean }) {
  return preview ? <PreviewInsights /> : <SavedInsights />;
}

function PreviewInsights() {
  const { periods } = usePreviewJournal();
  const recent = [...periods].sort((a, b) => a.start.localeCompare(b.start)).slice(-7);
  const rows = recent.slice(1).map((period, index) => ({
    label: readableDay(period.start),
    knownLength: (Date.parse(period.start) - Date.parse(recent[index].start)) / 86_400_000,
  }));
  const completed = periods.filter((period) => period.end).length;
  return <>
    <PageHeader title="Insights" description="See the intervals between the starts in your period log." />
    {!rows.length ? <Empty title="Your patterns will appear here" text="Add three start dates to see how your recorded intervals compare." to="/home" /> : <>
      <div className="metric-grid">
        <div className="panel"><p className="eyebrow">Recent average</p><strong>{number(rows.reduce((sum, row) => sum + row.knownLength, 0) / rows.length)}</strong><p>days per recorded interval</p></div>
        <div className="panel"><p className="eyebrow">Period starts</p><strong>{periods.length}</strong><p>in this tab’s log</p></div>
        <div className="panel"><p className="eyebrow">Periods with an end date</p><strong>{completed}</strong><p>in this tab’s log</p></div>
      </div>
      <section className="panel"><h2>Recorded cycle lengths</h2><p>Days between up to the seven most recent recorded starts.</p>
        <Suspense fallback={<Pending label="Loading chart…" />}><CycleChart rows={rows} /></Suspense>
        <details><summary>Chart data</summary><table className="data-table">
          <thead><tr><th scope="col">Period start</th><th scope="col">Interval in days</th></tr></thead>
          <tbody>{rows.map((row, index) => <tr key={recent[index + 1].id}>
            <td>{readableDay(recent[index + 1].start, { year: "numeric" })}</td><td>{row.knownLength}</td>
          </tr>)}</tbody>
        </table></details>
      </section>
    </>}
  </>;
}

function SavedInsights() {
  const metrics = useQuery({ queryKey: ["insights"], queryFn: ({ signal }) => api<Insights>("/insights", { signal }) });
  const history = useQuery({ queryKey: ["history"], queryFn: ({ signal }) => api<Page<History>>("/cycles/history?limit=24", { signal }) });
  if (metrics.isPending || history.isPending) return <Pending />;
  if (metrics.error || history.error) return <ErrorNotice error={metrics.error || history.error}
    retry={() => { void metrics.refetch(); void history.refetch(); }} />;
  const summary = metrics.data!;
  const rows = history.data!.items.slice().reverse().map((row) => ({ ...row, label: readableDay(row.start_date),
    knownLength: row.history_gap ? null : row.length }));
  return <>
    <PageHeader title="Insights" description="Explore patterns in the dates and symptoms you’ve recorded." />
    <div className="metric-grid">
      <div className="panel"><p className="eyebrow">Average interval</p><strong>{number(summary.lengths.mean)}</strong><p>{summary.lengths.count} completed intervals</p></div>
      <div className="panel"><p className="eyebrow">Average bleed duration</p><strong>{number(summary.durations.mean)}</strong><p>{summary.durations.count} closed episodes</p></div>
      <div className="panel"><p className="eyebrow">Cycle variability</p><strong>{number(summary.lengths.sd)}</strong><p>Sample standard deviation in days</p></div>
    </div>
    {summary.lengths.count > 0 ? <section className="panel"><h2>Recorded cycle lengths</h2><p>Days between recorded starts. Marked gaps are omitted.</p>
      <Suspense fallback={<Pending label="Loading chart…" />}><CycleChart rows={rows} /></Suspense>
      <details><summary>Chart data</summary><table className="data-table"><thead><tr><th scope="col">Start</th><th scope="col">Interval</th><th scope="col">Bleeding</th></tr></thead>
        <tbody>{rows.map((row) => <tr key={row.start_date}><td>{readableDay(row.start_date, { year: "numeric" })}</td>
          <td>{row.history_gap ? "Marked gap" : number(row.length)}</td><td>{row.duration ?? (row.end_unknown ? "Unknown" : "Open")}</td></tr>)}</tbody></table></details>
    </section> : <Empty title="More history is needed" text="Add at least two period starts to see cycle lengths." to="/log?tab=period" />}
    <div className="card-grid">
      <section className="panel"><h2>Pattern observations</h2>
        {summary.observations.length ? <ul className="plain-list">{summary.observations.map((item) => <li key={item.code}>{item.message}</li>)}</ul>
          : <p>No observations from recorded dates yet.</p>}
        <p className="caption">{summary.missing_history_count} marked gaps · Shortest {number(summary.lengths.shortest)} · Longest {number(summary.lengths.longest)} days</p>
      </section>
      <section className="panel"><h2>Symptom frequency</h2>
        {summary.symptoms.length ? <ul className="record-list">{summary.symptoms.map((item) => <li key={item.name}><span>{item.name}</span><strong>{item.count} days</strong></li>)}</ul> :
          <p>No symptom entries yet. Days without check-ins are unknown.</p>}
      </section>
      <section className="panel"><h2>Estimate history</h2>
        {summary.accuracy ? <p>{summary.accuracy.count} earlier estimates compared with newly recorded starts.
          Mean absolute error {number(summary.accuracy.mae)} days, {number(summary.accuracy.window_coverage * 100)}% in-window,
          mean window {number(summary.accuracy.mean_width)} days.</p> : <p>At least three estimates made before a later recorded start are needed to report accuracy.</p>}
      </section>
    </div>
  </>;
}
