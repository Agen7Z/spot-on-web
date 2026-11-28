import { useMutation, useQuery } from "@tanstack/react-query";
import { Bell, Download, LogOut, ShieldCheck, UserRound } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, loadSession, refreshData, saveSession } from "../api";
import type { Consent, Preferences, Profile, Session } from "../types";
import { Brand, ErrorNotice, PageHeader, Pending, submit, titleCase } from "../ui";
import { ContextSelect } from "./auth";

function tags(value: FormDataEntryValue | null) {
  return String(value ?? "").split(",").map((tag) => tag.trim()).filter(Boolean);
}

export function SettingsPage({ session }: { session: Session }) {
  const profile = useQuery({ queryKey: ["profile"], queryFn: ({ signal }) => api<Profile>("/users/me", { signal }) });
  const preferences = useQuery({ queryKey: ["preferences"], queryFn: ({ signal }) => api<Preferences>("/users/me/preferences", { signal }) });
  const logout = useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => saveSession(null),
  });
  if (profile.isPending || preferences.isPending) return <Pending />;
  if (profile.error || preferences.error) return <ErrorNotice error={profile.error || preferences.error}
    retry={() => { void profile.refetch(); void preferences.refetch(); }} />;
  return <>
    <PageHeader title="Settings" description={session.user.email} action={<Link className="button secondary" to="/privacy"><ShieldCheck size={18} /> Privacy</Link>} />
    {session.onboarded ? <ProfileForm profile={profile.data!} /> :
      <section className="panel"><h2>Tracking is paused</h2><Link className="button primary" to="/onboarding">Set up tracking</Link></section>}
    <PreferenceForm value={preferences.data!} onboarded={session.onboarded} />
    <section className="panel"><h2><ShieldCheck size={19} /> Account security</h2>
      {!session.user.demo && session.user.login_method === "password" && <SessionSecurity />}
      <button className="button secondary" disabled={logout.isPending} onClick={() => logout.mutate()}><LogOut size={17} /> Sign out</button>
      <ErrorNotice error={logout.error} />
    </section>
  </>;
}

function ProfileForm({ profile }: { profile: Profile }) {
  const save = useMutation({
    mutationFn: (data: FormData) => api("/users/me", { method: "PATCH", body: {
      timezone: data.get("timezone"), display_name: data.get("display_name") || null,
      adult_confirmed: true, tracking_consent: true, tracking_only: data.has("tracking_only"),
      cycle_context: data.get("cycle_context") || null,
    } }),
    onSuccess: refreshData,
  });
  return <section className="panel"><h2><UserRound size={19} /> Profile and tracking</h2>
    <form className="form-stack" onSubmit={submit((data) => save.mutate(data))}>
      <div className="field-grid">
        <label>Display name<input name="display_name" defaultValue={profile.display_name ?? ""} maxLength={80} /></label>
        <label>Timezone<input name="timezone" defaultValue={profile.timezone} required /></label>
        <label>Cycle context<ContextSelect value={profile.cycle_context ?? ""} /></label>
      </div>
      <label className="check"><input type="checkbox" name="tracking_only" defaultChecked={profile.tracking_only} /> Tracking only. Hide calendar estimates.</label>
      <ErrorNotice error={save.error} />{save.isSuccess && <p className="notice success" role="status">Profile saved.</p>}
      <button className="button primary" disabled={save.isPending} type="submit">Save profile</button>
    </form>
  </section>;
}

function PreferenceForm({ value, onboarded }: { value: Preferences; onboarded: boolean }) {
  const save = useMutation({
    mutationFn: (data: FormData) => api("/users/me/preferences", { method: "PATCH", body: {
      usual_cycle_days: Number(data.get("usual_cycle_days")) || null,
      dietary: tags(data.get("dietary")), exclusions: tags(data.get("exclusions")),
      reminders_enabled: data.has("reminders_enabled"), reminder_offsets: data.getAll("offsets").map(Number),
      local_send_time: data.get("local_send_time"), email_detail_opt_in: data.has("email_detail_opt_in"),
    } }),
    onSuccess: refreshData,
  });
  return <section className="panel"><h2><Bell size={19} /> Care and reminders</h2>
    <form className="form-stack" onSubmit={submit((data) => save.mutate(data))}>
      <div className="field-grid">
        <label>Usual cycle length<input name="usual_cycle_days" type="number" min={15} max={120} defaultValue={value.usual_cycle_days ?? ""} /></label>
        <label>Dietary preferences <small>Comma separated</small><input name="dietary" defaultValue={value.dietary.join(", ")} placeholder="Vegetarian" /></label>
        <label>Food exclusions <small>Comma separated</small><input name="exclusions" defaultValue={value.exclusions.join(", ")} placeholder="Lentils, berries" /></label>
      </div>
      <fieldset><legend>Demo email reminders</legend><p className="caption">Reminders are stored in the local fake mailbox. Eligible estimates need a closed period.</p>
        <label className="check"><input type="checkbox" name="reminders_enabled" disabled={!onboarded} defaultChecked={value.reminders_enabled} /> Enable reminders</label>
        <div className="actions">{[2, 3].map((offset) => <label className="check" key={offset}>
          <input name="offsets" value={offset} type="checkbox" defaultChecked={value.reminder_offsets.includes(offset)} /> {offset} days before
        </label>)}</div>
        <label>Send time in your timezone<input name="local_send_time" type="time" defaultValue={value.local_send_time.slice(0, 5)} required /></label>
        <label className="check"><input type="checkbox" name="email_detail_opt_in" defaultChecked={value.email_detail_opt_in} /> Include the estimated period window in the message</label>
      </fieldset>
      <ErrorNotice error={save.error} />{save.isSuccess && <p className="notice success" role="status">Preferences saved.</p>}
      <button className="button primary" disabled={save.isPending} type="submit">Save preferences</button>
    </form>
  </section>;
}

function SessionSecurity() {
  const revoke = useMutation({ mutationFn: (data: FormData) => api<{ message: string }>("/auth/revoke-others", {
    method: "POST", body: { password: data.get("password") },
  }) });
  return <form className="form-stack" onSubmit={submit((data) => revoke.mutate(data))}>
    <label>Current password<input name="password" type="password" autoComplete="current-password" required /></label>
    <div className="actions"><button className="button secondary" type="submit" disabled={revoke.isPending}>Sign out other sessions</button>
      <Link to="/forgot">Reset password</Link></div>
    <ErrorNotice error={revoke.error} />{revoke.data && <p className="notice success" role="status">{revoke.data.message}</p>}
  </form>;
}

export function PrivacyPage({ session }: { session: Session }) {
  const navigate = useNavigate();
  const [action, setAction] = useState<"delete" | "revoke" | null>(null);
  const google = session.user.login_method === "google";
  const publicJournal = session.user.public_demo;
  const logout = useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => { saveSession(null); navigate("/"); },
  });
  const history = useQuery({ queryKey: ["consents"], queryFn: ({ signal }) => api<Consent[]>("/privacy/consents", { signal }) });
  const download = useMutation({
    mutationFn: () => api<unknown>("/privacy/export"),
    onSuccess: (payload) => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = "spot-on-export.json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 3000);
    },
  });
  const confirm = useMutation({
    mutationFn: (data: FormData) => api(action === "delete" ? "/privacy/account" : "/privacy/revoke-tracking",
      { method: action === "delete" ? "DELETE" : "POST", body: { password: data.get("password") } }),
    onSuccess: async () => {
      if (action === "delete") { saveSession(null); navigate("/"); return; }
      const updated = await loadSession(new AbortController().signal);
      saveSession(updated);
      setAction(null);
    },
  });
  const reauth = useMutation({
    mutationFn: (data: FormData) => api<Session>("/auth/login", { method: "POST",
      body: { email: session.user.email, password: data.get("password") } }),
    onSuccess: (updated) => { saveSession(updated); download.mutate(); },
  });
  return <>
    <PageHeader title="Privacy" description="Download your journal, change consent, or remove your account."
      action={<Link className="button secondary" to="/privacy-policy">Privacy policy</Link>} />
    {publicJournal && <section className="panel"><h2>Your period log</h2>
      <p>Your dates stay in this tab. To keep them, download the period log before signing out or refreshing.</p>
      <Link className="button secondary" to="/log">Open period log</Link>
    </section>}
    <section className="panel"><h2>{publicJournal ? "Export sample data" : "Export your data"}</h2>
      <p>{publicJournal ? "This export contains your profile and the sample records included with your account." :
        "The JSON file contains your profile, consent, periods, check-ins, forecasts, reminders, and care feedback."}</p>
      <button className="button primary" disabled={download.isPending} onClick={() => download.mutate()}><Download size={18} /> {publicJournal ? "Export sample data" : "Export data"}</button>
      <ErrorNotice error={download.error} />
      {google && download.isError && <a className="button secondary" href="/api/v1/auth/google/start?next=/privacy">Sign in with Google again</a>}
      {!session.user.demo && !google && download.isError && <form className="form-stack" onSubmit={submit((data) => reauth.mutate(data))}>
        <label>Confirm password for export<input name="password" type="password" autoComplete="current-password" required /></label>
        <button className="button secondary" type="submit" disabled={reauth.isPending}>Sign in and export</button>
        <ErrorNotice error={reauth.error} />
      </form>}
    </section>
    <section className="panel"><h2>Consent history</h2>
      {history.isPending && <Pending />}<ErrorNotice error={history.error} retry={() => void history.refetch()} />
      {history.data?.length ? <ul className="record-list">{history.data.map((entry, index) =>
        <li key={`${entry.created_at}-${index}`}><span><strong>{titleCase(entry.purpose)}</strong><small>{new Date(entry.created_at).toLocaleString()} · {entry.policy_version}</small></span>
          <span>{entry.granted ? "Granted" : "Withdrawn"}</span></li>)}</ul> : <p>No consent records.</p>}
    </section>
    <section className="panel"><h2>Tracking and account controls</h2>
      <p>{publicJournal ? "Deleting your account removes your profile and its sample records." :
        "Withdrawing tracking consent pauses the journal and cancels reminders. Export stays available while the account exists."}</p>
      <div className="actions">
        {publicJournal && <button className="button secondary" disabled={logout.isPending} onClick={() => logout.mutate()}><LogOut size={17} /> Sign out</button>}
        {session.onboarded && !publicJournal && <button className="button secondary" onClick={() => { confirm.reset(); setAction("revoke"); }}>Withdraw tracking consent</button>}
        <button className="button danger" onClick={() => { confirm.reset(); setAction("delete"); }}>Delete account</button>
      </div>
      <ErrorNotice error={logout.error} />
      {action && <form className="form-stack confirmation" key={action} onSubmit={submit((data) => confirm.mutate(data))}>
        <p>{action === "delete" ? "Delete this account and its saved records permanently?" : "Pause tracking and turn off reminders?"}</p>
        <label>{session.user.demo ? "Type DELETE DEMO to confirm" : google ? "Type CONFIRM" : "Current password"}
          <input name="password" type={session.user.demo || google ? "text" : "password"} autoComplete={session.user.demo || google ? "off" : "current-password"} required />
        </label>
        <ErrorNotice error={confirm.error} />
        {google && confirm.isError && <a className="button secondary" href="/api/v1/auth/google/start?next=/privacy">Sign in with Google again</a>}
        <div className="actions"><button className={action === "delete" ? "button danger" : "button primary"} type="submit" disabled={confirm.isPending}>
          {action === "delete" ? "Confirm account deletion" : "Confirm withdrawal"}
        </button><button className="button secondary" type="button" onClick={() => setAction(null)}>Cancel</button></div>
      </form>}
    </section>
  </>;
}

export function PrivacyPolicy() {
  return <main className="public-shell"><Brand /><article className="panel legal">
    <h1>Privacy and retention</h1><p className="caption">Academic prototype policy · demo-v1</p>
    <h2>What Spot-On stores</h2><p>Account credentials, consent choices, dates, optional symptoms and notes, and derived forecasts stay in the local project database. Use synthetic information.</p>
    <h2>Sign-in and email</h2><p>Classroom sign-in can use Google or emailed codes and stores your account email. The public demo uses a pseudonymous Google identifier and sample records. Spot-On sends no journal entries, symptoms, or period dates to these sign-in providers.</p>
    <h2>Reminders</h2><p>The local reminder worker uses a fake mailbox. Reminder consent is separate from tracking consent.</p>
    <h2>Retention and controls</h2><p>Records are kept in the local database until the account is deleted. Development database exports and backups are managed separately by the local operator. The application provides consent history, export, session revocation, and account deletion.</p>
    <Link to="/">Back to Spot-On</Link>
  </article></main>;
}
