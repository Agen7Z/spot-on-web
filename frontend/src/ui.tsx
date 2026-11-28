import type { FormEvent, ReactNode } from "react";
import { AlertCircle, ArrowRight, Heart, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import type { Safety } from "./types";

export function readableDay(date: string, options?: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat("en", {
    month: "short", day: "numeric", ...options, timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

export function addDays(day: string, days: number) {
  const date = new Date(`${day}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function titleCase(value: string) {
  return value.replaceAll("_", " ").replaceAll("-", " ").replace(/^./, (s) => s.toUpperCase());
}

export function submit(action: (data: FormData) => void) {
  return (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    action(new FormData(event.currentTarget));
  };
}

export function Brand() {
  return <Link className="brand" to="/"><span className="brand-mark"><Heart size={20} /></span>Spot-On<span className="brand-dot">.</span></Link>;
}

export function PageHeader({ title, description, action }: {
  title: string; description: string; action?: ReactNode;
}) {
  return <header className="page-heading"><div><h1>{title}</h1><p>{description}</p></div>{action}</header>;
}

export function Pending({ label = "Loading your information…" }: { label?: string }) {
  return <div className="panel loading" role="status"><span className="shimmer" />{label}</div>;
}

export function ErrorNotice({ error, retry }: { error: unknown; retry?: () => void }) {
  if (!error) return null;
  return <div className="notice error" role="alert"><AlertCircle size={19} />
    <div>{error instanceof Error ? error.message : "Please try again."}
    {retry && <button className="text-button" type="button" onClick={retry}>Try again</button>}</div>
  </div>;
}

export function SafetyNotice({ safety }: { safety: Safety | null | undefined }) {
  if (!safety) return null;
  return <section className="notice safety" role="alert"><ShieldCheck size={22} />
    <div><h2>{safety.title}</h2><p>{safety.message}</p>
    {safety.source_url && <a href={safety.source_url} target="_blank" rel="noreferrer">Read the source</a>}</div>
  </section>;
}

export function Empty({ title, text, to }: { title: string; text: string; to?: string }) {
  return <section className="panel empty"><Heart size={24} /><h2>{title}</h2><p>{text}</p>
    {to && <Link className="button secondary" to={to}>Add a record <ArrowRight size={16} /></Link>}
  </section>;
}
