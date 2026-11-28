import { useMutation, useQuery } from "@tanstack/react-query";
import { CalendarDays, ClipboardList, LockKeyhole, TrendingUp } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, saveSession } from "../api";
import journalCover from "../assets/journal-cover.webp";
import type { Session } from "../types";
import { Brand, ErrorNotice, Pending, submit } from "../ui";

function useAuthMethods() {
  return useQuery({
    queryKey: ["auth-methods"],
    queryFn: ({ signal }) => api<{ google: boolean; password: boolean; local: boolean; public_demo: boolean }>("/auth/methods", { signal }),
  });
}

export function Landing({ session }: { session: Session | null }) {
  const navigate = useNavigate();
  const methods = useAuthMethods();
  const demo = useMutation({
    mutationFn: () => api<Session>("/auth/demo", { method: "POST" }),
    onSuccess: (data) => { saveSession(data); navigate("/home"); },
  });
  return <main className="landing">
    <header className="public-top"><Brand /><nav aria-label="Account">
      <a className="landing-nav-guide" href="#how-it-works">How it works</a>
      <Link to="/privacy-policy">Privacy</Link>
      <Link className="button secondary" to={session ? "/home" : "/login"}>
        {session ? "Open tracker" : "Sign in"}
      </Link>
    </nav></header>
    <section className="hero">
      <div className="hero-copy">
        <p className="eyebrow">Period tracking &amp; forecasts</p>
        <h1>Understand your cycle. <em>Plan a little ahead.</em></h1>
        <p>Start with your last three periods. See an estimated window for your next start, and keep the forecast up to date as you log new periods.</p>
        <div className="actions">
          {!session && methods.data?.google && <a className="button primary" href="/api/v1/auth/google/start">Continue with Google</a>}
          {(session || !methods.data?.google || methods.data?.password) &&
          <Link className={methods.data?.google && !session ? "button secondary" : "button primary"} to={session ? "/home" : methods.data?.password ? "/register" : "/login"}>
            {session ? "Open your tracker" : methods.data?.password ? "Create an account" : "Sign in"}
          </Link>}
          {methods.data?.local && <button className="button secondary" disabled={demo.isPending} type="button" onClick={() => demo.mutate()}>
            {demo.isPending ? "Starting demo…" : "Try synthetic demo"}
          </button>}
        </div>
        <ErrorNotice error={demo.error || methods.error} retry={methods.error ? () => void methods.refetch() : undefined} />
        {methods.data?.public_demo && <p className="hero-privacy"><LockKeyhole size={16} /> Your period dates stay in this browser tab.</p>}
      </div>
      <div className="hero-visual">
        <img src={journalCover} alt="" width="1000" height="1000" fetchPriority="high" />
      </div>
    </section>
    <section className="landing-how" id="how-it-works" aria-labelledby="how-heading">
      <h2 id="how-heading">How it works</h2>
      <div className="landing-features">
        <article><CalendarDays /><h3>Add three starts</h3><p>Enter the first day of each of your last three periods.</p></article>
        <article><TrendingUp /><h3>See your forecast</h3><p>Get an estimated start and a window based on your recorded intervals.</p></article>
        <article><ClipboardList /><h3>Keep a period log</h3><p>Log each new start and add the end date when bleeding finishes. You can edit earlier entries.</p></article>
      </div>
    </section>
    <footer className="landing-footer">
      <p>Academic prototype for adults. Use synthetic records. Estimates are for planning.</p>
      <Link to="/privacy-policy">Privacy and retention</Link>
    </footer>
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
  const methods = useAuthMethods();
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
  const googleResult = new URLSearchParams(location.search).get("google");
  const googleMessage = googleResult === "invite" ? "This Google account is outside the classroom invite list." :
    googleResult === "existing" ? "This email already has a password account. Sign in with your password." :
    googleResult === "unavailable" ? "Google sign-in could not be completed. Try again." : null;
  const needsEmail = ["login", "register", "forgot"].includes(mode);
  const needsPassword = ["login", "register", "verify", "reset"].includes(mode);
  const needsToken = mode === "verify" || mode === "reset";
  return <main className="public-shell auth-shell"><Brand />
    <div className="auth-layout">
    <section className="panel auth-panel">
      <h1>{form.title}</h1>
      {googleMessage && <p className="notice error" role="alert">{googleMessage}</p>}
      {methods.isPending && <Pending label="Loading sign-in options…" />}
      <ErrorNotice error={methods.error} retry={() => void methods.refetch()} />
      {methods.data?.google && ["login", "register"].includes(mode) &&
        <a className="button primary" href="/api/v1/auth/google/start">Continue with Google</a>}
      {methods.data && !methods.data.password && (
        <p>{methods.data.google ? (methods.data.public_demo ?
          "Sign in with your Google account to open the period forecast." :
          "Use your invited Google account to open the classroom journal.") :
          "Google sign-in is being set up."}</p>
      )}
      {location.state?.notice && <p className="notice success" role="status">{location.state.notice}</p>}
      {methods.data?.password && needsToken && <p>{methods.data.local ?
        "Retrieve the code from the local fake mailbox using the command in the project README." :
        "Check your inbox for the Spot-On code."}</p>}
      {methods.data?.password && mode === "register" && <p>{methods.data.local ?
        "Use a synthetic email and a passphrase of at least 12 characters." :
        "Use your invited email address and a passphrase of at least 12 characters."}</p>}
      {methods.data?.password && <form className="form-stack" key={mode} onSubmit={submit((data) => mutation.mutate(data))}>
        {needsEmail && <label>Email address<input name="email" type="email" autoComplete="email" required /></label>}
        {needsPassword && <label>Password<input name="password" type="password" minLength={12} maxLength={128}
          autoComplete={mode === "login" || mode === "verify" ? "current-password" : "new-password"} required /></label>}
        {needsToken && <label>{mode === "verify" ? "Verification code" : "Reset code"}<input name="token" autoComplete="one-time-code" required /></label>}
        <ErrorNotice error={mutation.error} />
        <button className="button primary" disabled={mutation.isPending} type="submit">{mutation.isPending ? "Working…" : form.action}</button>
      </form>}
      <div className="form-links">{mode === "login" && methods.data?.password ? <>
        <Link to="/forgot">Forgot password?</Link><Link to="/register">Create an account</Link>
      </> : mode !== "login" && <Link to="/login">Back to sign in</Link>}</div>
      <Link className="caption" to="/privacy-policy">Privacy and retention</Link>
    </section>
    <div className="auth-visual"><img src={journalCover} width="1000" height="1000" alt="" /></div>
    </div>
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
        previous_periods: [1, 2, 3].flatMap((index) => {
          const start = data.get(`start_date_${index}`);
          const end = data.get(`end_date_${index}`);
          return start || end ? [{ start_date: start, end_date: end || null, end_unknown: !end }] : [];
        }),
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
      <fieldset><legend>Add up to three earlier periods</legend>
        <p>Enter the dates bleeding started. Leave an end date blank if you don’t remember it.</p>
        {[1, 2, 3].map((index) => <fieldset key={index}><legend>Earlier period {index}</legend>
          <div className="field-grid">
            <label>Start date<input name={`start_date_${index}`} type="date" /></label>
            <label>End date<input name={`end_date_${index}`} type="date" /></label>
          </div>
        </fieldset>)}
      </fieldset>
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
