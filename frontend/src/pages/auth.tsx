import { useMutation } from "@tanstack/react-query";
import { CalendarDays, Heart, ShieldCheck, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, saveSession } from "../api";
import type { Session } from "../types";
import { Brand, ErrorNotice, submit } from "../ui";

export function Landing({ session }: { session: Session | null }) {
  const navigate = useNavigate();
  const demo = useMutation({
    mutationFn: () => api<Session>("/auth/demo", { method: "POST" }),
    onSuccess: (data) => { saveSession(data); navigate("/home"); },
  });
  return <main className="landing">
    <header className="public-top"><Brand /><nav aria-label="Account">
      <Link to="/privacy-policy">Privacy</Link>
      <Link className="button secondary" to={session ? "/home" : "/login"}>
        {session ? "Open tracker" : "Sign in"}
      </Link>
    </nav></header>
    <section className="hero">
      <div className="hero-copy">
        <p className="eyebrow"><Sparkles size={16} /> A private cycle journal</p>
        <h1>Understand your cycle. <em>Prepare for your needs.</em></h1>
        <p>Record periods and symptoms, see how patterns change, and plan ahead with estimated windows that show their uncertainty.</p>
        <div className="actions">
          <Link className="button primary" to={session ? "/home" : "/register"}>
            {session ? "Open your tracker" : "Create an account"}
          </Link>
          <button className="button secondary" disabled={demo.isPending} type="button" onClick={() => demo.mutate()}>
            {demo.isPending ? "Starting demo…" : "Try synthetic demo"}
          </button>
        </div>
        <ErrorNotice error={demo.error} />
        <p className="caption">Academic prototype for adults. Use synthetic records. Calendar estimates have no clinical validation.</p>
      </div>
      <div className="hero-visual" aria-hidden="true">
        <div className="orbit orbit-one" /><div className="orbit orbit-two" />
        <div className="hero-note"><CalendarDays size={34} /><span>Make space to check in</span><Heart size={19} /></div>
      </div>
    </section>
    <section className="landing-features" aria-label="Features">
      <article><CalendarDays /><h2>See your history</h2><p>Record bleeding, spotting, and daily check-ins in one place.</p></article>
      <article><Heart /><h2>Find relevant care</h2><p>Explore sourced wellness ideas alongside clear limits and safety guidance.</p></article>
      <article><ShieldCheck /><h2>Control your records</h2><p>Choose what to share, turn off reminders, and export or delete your journal.</p></article>
    </section>
  </main>;
}

const forms = {
  login: { title: "Sign in", action: "Sign in", path: "login" },
  register: { title: "Create your account", action: "Create account", path: "register" },
  verify: { title: "Verify your email", action: "Verify email", path: "verify-email" },
  forgot: { title: "Reset your password", action: "Request reset", path: "forgot-password" },
  reset: { title: "Choose a new password", action: "Save new password", path: "reset-password" },
} as const;

export function AuthPage({ mode }: { mode: keyof typeof forms }) {
  const navigate = useNavigate();
  const form = forms[mode];
  const mutation = useMutation({
    mutationFn: (data: FormData) => api<Session & { message?: string }>(`/auth/${form.path}`, {
      method: "POST", body: Object.fromEntries([...data].map(([key, value]) => [key, key === "token" ? String(value).trim() : value])),
    }),
    onSuccess: (result) => {
      if (mode === "login") {
        saveSession(result);
        navigate(result.onboarded ? "/home" : "/onboarding", { replace: true });
      } else if (mode === "register") navigate("/verify");
      else if (mode === "forgot") navigate("/reset");
      else navigate("/login", { state: { notice: result.message } });
    },
  });
  const location = useLocation();
  const needsEmail = ["login", "register", "forgot"].includes(mode);
  const needsPassword = ["login", "register", "verify", "reset"].includes(mode);
  const needsToken = mode === "verify" || mode === "reset";
  return <main className="public-shell"><Brand />
    <section className="panel auth-panel">
      <h1>{form.title}</h1>
      {location.state?.notice && <p className="notice success" role="status">{location.state.notice}</p>}
      {needsToken && <p>Retrieve the code from the local fake mailbox using the command in the project README.</p>}
      {mode === "register" && <p>Use a synthetic email and a passphrase of at least 12 characters.</p>}
      <form className="form-stack" key={mode} onSubmit={submit((data) => mutation.mutate(data))}>
        {needsEmail && <label>Email address<input name="email" type="email" autoComplete="email" required /></label>}
        {needsPassword && <label>Password<input name="password" type="password" minLength={12} maxLength={128}
          autoComplete={mode === "login" || mode === "verify" ? "current-password" : "new-password"} required /></label>}
        {needsToken && <label>{mode === "verify" ? "Verification code" : "Reset code"}<input name="token" autoComplete="one-time-code" required /></label>}
        <ErrorNotice error={mutation.error} />
        <button className="button primary" disabled={mutation.isPending} type="submit">{mutation.isPending ? "Working…" : form.action}</button>
      </form>
      <div className="form-links">{mode === "login" ? <>
        <Link to="/forgot">Forgot password?</Link><Link to="/register">Create an account</Link>
      </> : <Link to="/login">Back to sign in</Link>}</div>
      <Link className="caption" to="/privacy-policy">Privacy and retention</Link>
    </section>
  </main>;
}

export function Onboarding({ session }: { session: Session }) {
  const navigate = useNavigate();
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  const mutation = useMutation({
    mutationFn: (data: FormData) => api<Session>("/users/me/onboarding", {
      method: "POST",
      body: {
        profile: {
          timezone: data.get("timezone"), display_name: data.get("display_name") || null,
          adult_confirmed: data.has("adult_confirmed"), tracking_consent: data.has("tracking_consent"),
          cycle_context: data.get("cycle_context") || null, tracking_only: data.has("tracking_only"),
        },
        usual_cycle_days: Number(data.get("usual_cycle_days")) || null,
        reminders_enabled: data.has("reminders_enabled"),
        first_period: data.get("start_date")
          ? { start_date: data.get("start_date"), end_date: data.get("end_date") || null } : null,
      },
    }),
    onSuccess: (data) => { saveSession(data); navigate("/home", { replace: true }); },
  });
  return <main className="public-shell"><Brand /><section className="panel auth-panel wide">
    <h1>Set up your journal</h1><p>Choose what you want to track. You can change these settings later.</p>
    <form className="form-stack" onSubmit={submit((data) => mutation.mutate(data))}>
      <div className="field-grid">
        <label>Display name <small>Optional</small><input name="display_name" maxLength={80} /></label>
        <label>Timezone<input name="timezone" defaultValue={timezone} required /></label>
        <label>Usual cycle length <small>Optional</small><input name="usual_cycle_days" type="number" min={15} max={120} /></label>
        <label>Cycle context <small>Optional</small><ContextSelect /></label>
      </div>
      <details><summary>Add an earlier period</summary><div className="field-grid">
        <label>Start date<input name="start_date" type="date" /></label>
        <label>End date<input name="end_date" type="date" /></label>
      </div></details>
      <label className="check"><input type="checkbox" name="tracking_only" /> Track without cycle estimates</label>
      <label className="check"><input type="checkbox" name="reminders_enabled" /> Enable quiet demo reminders two days before an eligible estimate</label>
      <label className="check"><input type="checkbox" name="adult_confirmed" required /> I am 18 or older</label>
      <label className="check"><input type="checkbox" name="tracking_consent" required /> I agree to the local storage of my synthetic tracking data</label>
      <ErrorNotice error={mutation.error} />
      <button className="button primary" disabled={mutation.isPending} type="submit">Open journal</button>
    </form>
    {session.user.demo && <p className="caption">This account holds synthetic records.</p>}
  </section></main>;
}

export function ContextSelect({ value = "" }: { value?: string }) {
  return <select name="cycle_context" defaultValue={value}>
    <option value="">Prefer not to say</option><option value="hormonal_contraception">Hormonal contraception</option>
    <option value="pregnancy">Pregnancy</option><option value="postpartum">Postpartum or breastfeeding</option>
    <option value="perimenopause">Perimenopause</option>
  </select>;
}

export function Unsubscribe() {
  const [token] = useState(() => new URLSearchParams(window.location.hash.slice(1)).get("token"));
  const mutation = useMutation({
    mutationFn: () => api<{ message: string }>("/notifications/unsubscribe", { method: "POST", body: { token } }),
  });
  return <main className="public-shell"><Brand /><section className="panel auth-panel">
    <h1>Turn off reminders</h1>
    {mutation.isSuccess ? <p role="status">{mutation.data.message}</p> :
      <button className="button primary" disabled={!token || mutation.isPending} onClick={() => mutation.mutate()}>Confirm unsubscribe</button>}
    {!token && <p>Open the full link from your reminder, or change your reminder settings after signing in.</p>}
    <ErrorNotice error={mutation.error} /><Link to="/settings">Open settings</Link>
  </section></main>;
}
